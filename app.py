import hashlib
from flask import Flask, render_template, flash, redirect, request, url_for, session
import boto3
import db_helper
import helper_functions
from botocore.exceptions import ClientError

app = Flask(__name__)

#Boto3 DynamoDB Setup
dynamo = boto3.resource(
   'dynamodb',
   region_name = 'ap-southeast-2'
)
loginTable = dynamo.Table('TablaDeClientes')

#Session Setup
app.secret_key = 'HitchARideSuperSecretKey!!@#$@!'
app.config['SESSION_TYPE'] = 'filesystem'
app.debug = True

@app.route('/')
@app.route('/index', methods=['GET', 'POST'])
def index():
    if 'loggedin' in session:
        return redirect(url_for('home'))
    else:
        return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    def login():
        if 'loggedin' in session:
            return redirect(url_for('home'))
        else:
            if request.method == 'POST' and 'email' in request.form and 'password' in request.form:
                email = request.form['email'].lower()
                password = request.form['password']
                                
                # msg = helper_functions.verifyLogin(email, password, loginTable, s, context, sender_email, sender_password)
                msg = helper_functions.verifyLoginSimpliied(email, password, loginTable)
                
                if msg == "Logged in successfully!":
                    return redirect(url_for('home'))
                
                # if msg == "Validate Email":
                #     return render_template('validate_email.html')

                else:
                    return render_template('login.html', msg = msg, email = email)
            
            if 'msg' in session:
                msg = session.get('msg')
                session.pop('msg', None)
                return render_template('login.html', msg = msg)
            else:
                return render_template('login.html')

@app.route('/logout')
def logout():
    if 'loggedin' in session:
        session.pop('loggedin', None)
        session.pop('email', None)
        session.pop('firstname', None)
        session.pop('lastname', None)
        if session.get('admin') == 'True':
            session.pop('admin', None)
    
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'loggedin' in session:
        return redirect(url_for('home'))
    else:
        msg = ''
        details = ['', '', '', '']
        if request.method == 'POST':
            email = request.form['email'].lower()
            phone = request.form['phone']
            firstname = request.form['firstname'].lower().capitalize()
            lastname = request.form['lastname'].lower().capitalize()
            password = request.form['password']
            confirmPassword = request.form['confirmPassword']
            details = [email, phone, firstname, lastname]
            
            msg = helper_functions.verifyRegister(email, phone, firstname, lastname, password, confirmPassword, loginTable)
            
            if msg == "Success":
                loginTable.put_item(
                    Item={
                        'email': email,
                        'phone': phone,
                        'password' : hashlib.md5(str(password).encode()).hexdigest(),
                        'firstname' : firstname,
                        'lastname' : lastname,
                        'valid_email' : False,
                        'admin' : False,
                        'suspended' : False,
                        'suspended_count' : 0
                    }
                )
                
                # if helper_functions.sendEmailValidation(s, email, context, sender_email, sender_password):                    
                #     return render_template('validate_email.html')
                # else:
                #     msg = "An error has occured when sending email"

        # return render_template('register.html', msg = msg, details = details)
        return render_template('register.html', details = details)

# @app.route('/search_rides', methods=['POST'])
# def search_rides():
#     # Handle search logic here
#     pickup = request.form['pickup']
#     dropoff = request.form['dropoff']
#     preferred_date = request.form['preferred_date']
#     # Placeholder search logic
#     flash('Search results for rides will be displayed here.')
#     return redirect(url_for('index'))

@app.route('/about_us')
def about_us():
    return render_template('about_us.html')

@app.route('/how_to_use')
def how_to_use():
    return render_template('how_to_use.html')

if __name__ == '__main__':
    app.run(debug=True)

