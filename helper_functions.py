#Helper Functions that can be used all throughout the applicaiton
import re
import hashlib
from flask import session
from pytz import timezone
from datetime import datetime
import smtplib
from email.message import EmailMessage
import requests

gmaps_url = 'https://maps.googleapis.com/maps/api/geocode/json'

#checks if the input email is a valid email format
def validateEmail(email):
    if re.match("^\w+([-+.']\w+)*@\w+([-.]\w+)*\.\w+([-.]\w+)*$", email):
        return True
    else:
        return False

#checks if the input phone is a valid australian phone number format
def validatePhone(phone):
    if re.match("^(?:\+?(61))? ?(?:\((?=.*\)))?(0?[2-57-8])\)? ?(\d\d(?:[- ](?=\d{3})|(?!\d\d[- ]?\d[- ]))\d\d[- ]?\d[- ]?\d{3})$", phone):
        return True
    else:
        return False

#checks if the input name only contains letters A-Z
def validateName(name):
    if re.match("^[a-zA-Z]+$", name):
        return True
    else:
        return False

#checks if the input password meets our set password requirements
def validatePassword(password):
    if re.match("^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d!@#$%&*?~<>=+;:^]{8,}$", password):
        return True
    else:
        return False

#Verifies all of the input registration details and returns a message
def verifyRegister(email, phone, firstname, lastname, password, confirmPassword, loginTable):
    #Ensure form has been filled and checks if the email is in the database
    if email == '' or firstname == '' or lastname == '' or password == '' or confirmPassword == '' or phone == '':
        msg = 'Please complete all fields'
    else:
        try:
            account = loginTable.get_item(Key={"email": email})
            if account['Item']['email']:
                msg = 'Account already exists !'
        except KeyError:
            #Checks if the input details meet the software requirements
            if not validateEmail(email):
                msg = 'Invalid email address'
            elif not validatePhone(phone):
                msg = 'Invalid Phone Number'
            elif not validateName(firstname) or not validateName(lastname):
                msg = 'Name cannot contain numbers or special characters'
            elif not validatePassword(password):
                msg = 'Password must have eight characters, uppercase, lowercase and number'
            elif not password == confirmPassword:
                msg = 'Passwords do not match'
            else:
                msg = "Success"

    return msg

#Verifies the updated Phone and Name for the input user/email
def verifyUpdatedDetails(email, phone, firstname, lastname, loginTable):
    #Ensure form has been filled
    if email == '' or firstname == '' or lastname == '' or phone == '':
        msg = 'Please complete all feilds'
    else:
        try:
            #Checks if logged in user has an account
            if checkUserByEmail(email, loginTable):
                #Verifies Phone and Name inputs
                if not validatePhone(phone):
                    msg = 'Invalid Phone Number'
                elif not validateName(firstname) or not validateName(lastname):
                    msg = 'Name cannot contain numbers or special characters'
                else:
                    msg = "Success"    
        except KeyError:
            msg = 'Failed to Find Account'

    return msg

#Checks if the user exists in the AWS DynamoDB
def checkUserByEmail(email, loginTable):
    try:
        account = loginTable.get_item(Key={"email": email})
        if account['Item']['email']:
            return True
            
    except KeyError:
        return False

#Verifies the user login details and adds the user to the session
def verifyLogin(email, password, loginTable, s, context, sender_email, sender_password):
    try:
        #Checks if the form has been filled
        if email != '' and password != '':
            account = loginTable.get_item(Key={"email": email})
            if account['Item']['password'] == hashlib.md5(str(password).encode()).hexdigest():
                #Checks if the email has been verified
                if checkEmailValidation(email, loginTable):
                    if not checkEmailSuspended(email, loginTable):
                        session['loggedin'] = True
                        session['email'] = account['Item']['email']
                        session['firstname'] = account['Item']['firstname']
                        session['lastname'] = account['Item']['lastname']
                        
                        # Check if the 'admin' attribute is True and set session['admin'] accordingly
                        if 'admin' in account['Item'] and account['Item']['admin'] == True:
                            session['admin'] = True
                        else:
                            session['admin'] = False
                            
                        msg = 'Logged in successfully !'
                    else:
                        msg = 'Account has been suspended, Please contact support'
                else:
                    if sendEmailValidation(s, email, context, sender_email, sender_password):                    
                        return "Validate Email"
                    else:
                        msg = "An error has occured when sending email validation"
            else:
                msg = 'Incorrect username / password !'
        else:
                msg = 'Incorrect username / password !'
    except KeyError:
        msg = 'Incorrect username / password !'
    
    return msg

#Checks if the email has been verified
def checkEmailValidation(email, loginTable):
    account = loginTable.get_item(Key={"email": email})
    return account['Item']['valid_email']

#Checks if the email has been suspended
def checkEmailSuspended(email, loginTable):
    account = loginTable.get_item(Key={"email": email})
    return account['Item']['suspended']

#Verifies if the time input is in the future
def validateDateTime(input):
    if(timezone('Australia/Melbourne').localize(datetime.strptime(input, "%Y-%m-%dT%H:%M")) < datetime.now(timezone('Australia/Melbourne'))):
        return False
    else:
        return True

#Checks input data and uploads it to the DB
def verifyDrive(details, gmaps_key):
    #Ensures all forms have been filled out
    if (details[0] != '' and details[1] != '' and 
        details[2] != '' and details[3] != '' and 
        details[4] != '' and details[5] != ''):

        #Google Maps calls to locate the input address
        pickup_params = {
            "address": details[0],
            "key": gmaps_key
        }
        
        dropoff_params = {
            "address": details[1],
            "key": gmaps_key
        }

        pickup_response = requests.get(gmaps_url, params=pickup_params)
        dropoff_response = requests.get(gmaps_url, params=dropoff_params)

        #If located, searches if the addess is in Australia and has a road address
        if pickup_response.status_code == 200 and dropoff_response.status_code == 200:
            pickup = pickup_response.json()
            dropoff = dropoff_response.json()

            if pickup is None or dropoff is None:
                return "Invalid Pickup or Dropoff Street Address"
            try:
                #Pickup and Dropoff Checks
                if (pickup["results"][0]["address_components"][len(pickup["results"][0]["address_components"])-2]["long_name"] != "Australia" or 
                    dropoff["results"][0]["address_components"][len(dropoff["results"][0]["address_components"])-2]["long_name"] != "Australia"):
                    return "Pickup and Dropoff must be in Australia"
                
                if pickup["results"][0]["address_components"][1]["types"][0] != "route" and pickup["results"][0]["address_components"][0]["types"][0] != "route":
                    return "Invalid Pickup or Dropoff Street Address"
                    
                if dropoff["results"][0]["address_components"][1]["types"][0] != "route" and dropoff["results"][0]["address_components"][0]["types"][0] != "route":
                    return "Invalid Pickup or Dropoff Street Address"
                
            except IndexError:
                return "Invalid Pickup or Dropoff Street Address"
            
            if not validateDateTime(details[2]):
                return "Drive cannot be in the past"

            return "Valid"

        else:
            return "Unable to fetch address"
        
    else:
        return "All feilds must be completed"

#Finds the user details in Dynamo DB and returns the details
def getUserDetails(email, loginTable):
    account = loginTable.get_item(Key={"email": email})

    details={
        'email': account['Item']['email'],
        'phone': account['Item']['phone'],
        'firstname' : account['Item']['firstname'],
        'lastname' : account['Item']['lastname']
    }

    return details

#Send Email verification email
def sendEmailValidation(s, email, context, sender_email, sender_password):
    try:
        #Constructs the email
        token = s.dumps(email, salt='email-confirm')
        em = EmailMessage()
        em['From'] = sender_email
        em['To'] = email
        em['Subject'] = 'Account Registration'
        em.set_content(("Please use the following link to verify your account: https://hitcharide.azurewebsites.net/confirm_email/" + token))

        #Sends the email
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as smtp:
            smtp.login(sender_email, sender_password)
            smtp.sendmail(sender_email, email, em.as_string())
            smtp.close()
        
        return True
    
    except:
        return False

#Send Password Reset verification email
def sendResetPasswordVerification(s, email, context, sender_email, sender_password):
    try:
        #Constructs the email
        token = s.dumps(email, salt='reset-password')
        em = EmailMessage()
        em['From'] = sender_email
        em['To'] = email
        em['Subject'] = 'Password Reset'
        em.set_content(("Please use the following link to reset your password: https://hitcharide.azurewebsites.net/update_password/" + token))

        #Sends the email
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as smtp:
            smtp.login(sender_email, sender_password)
            smtp.sendmail(sender_email, email, em.as_string())
            smtp.close()
        
        return True
    
    except:
        return False
    
    #Verifies the user login details and adds the user to the session

def verifyLoginSimpliied(email, password, loginTable):
    try:
        #Checks if the form has been filled
        if email != '' and password != '':
            account = loginTable.get_item(Key={"email": email})
            if account['Item']['password'] == hashlib.md5(str(password).encode()).hexdigest():
                #Checks if the email has been verified
                # if checkEmailValidation(email, loginTable):
                #     if not checkEmailSuspended(email, loginTable):
                        session['loggedin'] = True
                        session['email'] = account['Item']['email']
                        session['firstname'] = account['Item']['firstname']
                        session['lastname'] = account['Item']['lastname']
                        
                        # Check if the 'admin' attribute is True and set session['admin'] accordingly
                        if 'admin' in account['Item'] and account['Item']['admin'] == True:
                            session['admin'] = True
                        else:
                            session['admin'] = False
                            
                        msg = 'Logged in successfully!'
                    # else:
                    #     msg = 'Account has been suspended, Please contact support'
                # else:
                #     if sendEmailValidation(s, email, context, sender_email, sender_password):                    
                #         return "Validate Email"
                #     else:
                #         msg = "An error has occured when sending email validation"
            else:
                msg = 'Incorrect username / password !'
        else:
                msg = 'Incorrect username / password !'
    except KeyError:
        msg = 'Incorrect username / password !'
    
    return msg