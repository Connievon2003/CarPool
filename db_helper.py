#Helper Functions that can be used to make calls to the database
import pymysql
from flask import session
from datetime import datetime, timedelta
import requests
from pytz import timezone
from geopy.distance import distance
import boto3
from botocore.exceptions import ClientError

gmaps_url = 'https://maps.googleapis.com/maps/api/geocode/json'

# Query to retrieve available rides where the user is a passenger based on the prefered location and time when logged in
def getSearchedRides(pickup, dropoff, preferred_date, db, gmaps_key):
    #Search restriction parameters
    searchRangeKM = 10.0
    daysSearchRange = timedelta(days=5)
    foundRides = []

    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        #Google Maps querie to confirm the input addresses
        pickup_params = {
            "address": pickup,
            "key": gmaps_key
        }
        
        dropoff_params = {
            "address": dropoff,
            "key": gmaps_key
        }

        pickup_response = requests.get(gmaps_url, params=pickup_params)
        dropoff_response = requests.get(gmaps_url, params=dropoff_params)

        if pickup_response.status_code == 200 and dropoff_response.status_code == 200:
            
            #Checks if the input address is valid
            if pickup_response.json()["status"] == "OK" and dropoff_response.json()["status"] == "OK":
                pickupCords = pickup_response.json()["results"][0]["geometry"]["location"]
                dropoffCords = dropoff_response.json()["results"][0]["geometry"]["location"]

                #Gets the available rides for calculations
                query = (
                    "SELECT * FROM trip "
                    "WHERE (driver_email != %s) "
                    "AND (trip_datetime > %s) "
                    "AND (status = 'Available') "
                    "AND (ride_full = False) "
                    "AND (passenger_1_email != %s) "
                    "AND (passenger_2_email != %s) "
                    "AND (passenger_3_email != %s) "
                    "ORDER BY trip_datetime;"
                )
                cursor.execute(query, (session.get('email'), datetime.now(timezone('Australia/Melbourne')).strftime("%Y-%m-%d %H:%M"),
                                        session.get('email'), session.get('email'), session.get('email')))
                result = cursor.fetchall()

                #Checks if the ride is within the search KM range and given timeframe
                for ride in result:
                    if distance((pickupCords["lat"], pickupCords["lng"]), (ride['trip_from_lat'], ride['trip_from_long'])).km <= searchRangeKM:
                        if distance((dropoffCords["lat"], dropoffCords["lng"]), (ride['trip_to_lat'], ride['trip_to_long'])).km <= searchRangeKM:
                            if ride['trip_datetime'] < (datetime.strptime(preferred_date,"%Y-%m-%d") + daysSearchRange) and ride['trip_datetime'] > (datetime.strptime(preferred_date,"%Y-%m-%d") - daysSearchRange):
                                foundRides.append(ride)
            
            return foundRides

    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve available rides based on the prefered location and time when not logged in
def getSearchedRidesNotLoggedIn(pickup, dropoff, preferred_date, db, gmaps_key):
    # Search restriction parameters
    searchRangeKM = 10
    daysSearchRange = timedelta(days=5)
    foundRides = []

    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        
        #Google Maps querie to confirm the input addresses
        pickup_params = {
            "address": pickup,
            "key": gmaps_key
        }
        
        dropoff_params = {
            "address": dropoff,
            "key": gmaps_key
        }

        pickup_response = requests.get(gmaps_url, params=pickup_params)
        dropoff_response = requests.get(gmaps_url, params=dropoff_params)

        if pickup_response.status_code == 200 and dropoff_response.status_code == 200:
            
            #Checks if the input address is valid
            if pickup_response.json()["status"] == "OK" and dropoff_response.json()["status"] == "OK":
                pickupCords = pickup_response.json()["results"][0]["geometry"]["location"]
                dropoffCords = dropoff_response.json()["results"][0]["geometry"]["location"]

                query = (
                    "SELECT * FROM trip "
                    "WHERE (trip_datetime > %s) "
                    "AND (status = 'Available') "
                    "AND (ride_full = False) "
                    "ORDER BY trip_datetime;"
                )
                cursor.execute(query, (datetime.now(timezone('Australia/Melbourne')).strftime("%Y-%m-%d %H:%M")))
                result = cursor.fetchall()

                #Checks if the ride is within the search KM range and given timeframe
                for ride in result:
                    if distance((pickupCords["lat"], pickupCords["lng"]), (ride['trip_from_lat'], ride['trip_from_long'])).km <= searchRangeKM:
                        if distance((dropoffCords["lat"], dropoffCords["lng"]), (ride['trip_to_lat'], ride['trip_to_long'])).km <= searchRangeKM:
                            if ride['trip_datetime'] < (datetime.strptime(preferred_date,"%Y-%m-%d") + daysSearchRange) and ride['trip_datetime'] > (datetime.strptime(preferred_date,"%Y-%m-%d") - daysSearchRange):
                                foundRides.append(ride)
            
            return foundRides

    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve the closes 10 available rides where the user is a passenger
def getInitialRidesRides(db):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        query = (
            "SELECT * FROM trip "
            "WHERE (driver_email != %s) "
            "AND (trip_datetime > %s) "
            "AND (status = 'Available') "
            "AND (ride_full = False) "
            "AND (passenger_1_email != %s) "
            "AND (passenger_2_email != %s) "
            "AND (passenger_3_email != %s) "
            "ORDER BY trip_datetime "
            "LIMIT 10;"
        )
        cursor.execute(query, (session.get('email'), datetime.now(timezone('Australia/Melbourne')).strftime("%Y-%m-%d %H:%M"),
                                session.get('email'), session.get('email'), session.get('email')))
        rides = cursor.fetchall()

        return rides

    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve the closes 10 available rides
def getInitialRidesNotLoggedIn(db):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        
        query = (
            "SELECT * FROM trip "
            "WHERE (trip_datetime > %s) "
            "AND (status = 'Available') "
            "AND (ride_full = False) "
            "ORDER BY trip_datetime "
            "LIMIT 10;"
        )
        cursor.execute(query, (datetime.now(timezone('Australia/Melbourne')).strftime("%Y-%m-%d %H:%M")))
        rides = cursor.fetchall()
        
        return rides

    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve booked drives where the user is the driver
def getBookedDrives(db, email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        query = (
            "SELECT * FROM trip "
            "WHERE driver_email = %s "
            "AND status = 'Available' "
            "ORDER BY trip_datetime;"
        )
        cursor.execute(query, (email))
        result = cursor.fetchall()
        return result
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve booked rides where the user is a passenger
def getBookedRides(db):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        query = (
            "SELECT * FROM trip "
            "WHERE status = 'Available' "
            "AND (passenger_1_email = %s "
            "OR passenger_2_email = %s "
            "OR passenger_3_email = %s) "
            "ORDER BY trip_datetime;"
        )
        cursor.execute(query, (session.get('email'), session.get('email'), session.get('email')))
        result = cursor.fetchall()
        return result

    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve booked drives history
def getBookedDrivesHistory(db, email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        query = (
            "SELECT * FROM trip "
            "WHERE driver_email = %s "
            "AND status != 'Available' "
            "ORDER BY trip_datetime;"
        )
        cursor.execute(query, (email))
        result = cursor.fetchall()
        return result
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Query to retrieve booked rides history
def getBookedRidesHistory(db):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        query = (
            "SELECT * FROM trip "
            "WHERE status != 'Available' "
            "AND (passenger_1_email = %s "
            "OR passenger_2_email = %s "
            "OR passenger_3_email = %s) "
            "ORDER BY trip_datetime;"
        )
        cursor.execute(query, (session.get('email'), session.get('email'), session.get('email')))
        result = cursor.fetchall()
        return result

    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

#Gets all drives a user has created
def getAllBookedDrives(db, email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        query = (
            "SELECT * FROM trip "
            "WHERE driver_email = %s "
            "ORDER BY trip_datetime;"
        )
        cursor.execute(query, (email))
        result = cursor.fetchall()
        return result
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()  

# returns the ride by the input trip_id
def getRideByTripID(trip_id, db):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        query = (
            "SELECT * FROM trip "
            "WHERE trip_id = %s"
        )
        cursor.execute(query, (trip_id,))
        result = cursor.fetchone()
        return result
        
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Adds the passengers email to the input ride
def addPassenger(selected_ride, db, user_email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        if (selected_ride['passenger_1_email'] == user_email or 
            selected_ride['passenger_2_email'] == user_email or 
            selected_ride['passenger_3_email'] == user_email):

            return "Passenger is already in this ride"
        
        if selected_ride['passenger_1_email'] == '':
            # If passenger_1_email is empty, assign the user's email
            update_query = (
                "UPDATE trip "
                "SET passenger_1_email = %s "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, (user_email, selected_ride["trip_id"]))
            selected_ride['passenger_1_email'] = user_email

        elif selected_ride['passenger_2_email'] == '':
            # If passenger_2_email is empty, assign the user's email
            update_query = (
                "UPDATE trip "
                "SET passenger_2_email = %s "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, (user_email, selected_ride["trip_id"]))
            selected_ride['passenger_2_email'] = user_email

        elif selected_ride['passenger_3_email'] == '':
            # If passenger_3_email is empty, assign the user's email
            update_query = (
                "UPDATE trip "
                "SET passenger_3_email = %s "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, (user_email, selected_ride["trip_id"]))
            selected_ride['passenger_3_email'] = user_email
            
        else:
            return "This ride is already full."
        
        #Sets the ride to full if passengers are full
        if selected_ride['passenger_1_email'] != '' and selected_ride['passenger_2_email'] != '' and selected_ride['passenger_3_email'] != '':
            update_query = (
                "UPDATE trip "
                "SET ride_full = True "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, (selected_ride["trip_id"]))
             
        db.commit()
        return "Success"
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Removes the passengers email from the input ride
def removePassenger(selected_ride, db, user_email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        if selected_ride['passenger_1_email'] == user_email:
            # Removed passenger from trip
            update_query = (
                "UPDATE trip "
                "SET passenger_1_email = '', ride_full = False "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, selected_ride["trip_id"])

        elif selected_ride['passenger_2_email'] == user_email:
            # Removed passenger from trip
            update_query = (
                "UPDATE trip "
                "SET passenger_2_email = '', ride_full = False "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, selected_ride["trip_id"])

        elif selected_ride['passenger_3_email'] == user_email:
            # Removed passenger from trip
            update_query = (
                "UPDATE trip "
                "SET passenger_3_email = '', ride_full = False "
                "WHERE trip_id = %s "
                "AND status = 'Available';"
            )
            cursor.execute(update_query, selected_ride["trip_id"])

        else:
            return "Passenger is not in this ride"
        
        db.commit()
        return "Success"
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Sets the ride status to Cancelled
def removeRide(selected_ride, db, user_email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        update_query = (
                "UPDATE trip "
                "SET status = 'Cancelled' "
                "WHERE trip_id = %s "
                "AND driver_email = %s;"
            )
        cursor.execute(update_query, (selected_ride["trip_id"], user_email))

        db.commit()
        return "Success"
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Sets the ride status to Completed
def completeRide(selected_ride, db, user_email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        update_query = (
                "UPDATE trip "
                "SET status = 'Complete' "
                "WHERE trip_id = %s "
                "AND driver_email = %s;"
            )
        cursor.execute(update_query, (selected_ride["trip_id"], user_email))

        db.commit()
        return "Success"
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Sets the ride status to Completed
def availableRide(selected_ride, db, user_email):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        update_query = (
                "UPDATE trip "
                "SET status = 'Available' "
                "WHERE trip_id = %s "
                "AND driver_email = %s;"
            )
        cursor.execute(update_query, (selected_ride["trip_id"], user_email))

        db.commit()
        return "Success"
    
    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()

# Adds a new drive to the database
def addDrive(details, db, gmaps_key):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        #Google Maps querie to confirm the input addresses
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

        #Checks if the input address is valid then adds the drive to the db
        if pickup_response.status_code == 200 and dropoff_response.status_code == 200:
            pickup = pickup_response.json()
            dropoff = dropoff_response.json()

            sql = (
                    "insert into trip "
                    "(driver_email, trip_datetime, trip_from, trip_to, car_make, car_colour, car_rego, trip_from_lat, trip_from_long, trip_to_lat, trip_to_long) " 
                    "values ( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);"
                ) 
            cursor.execute(sql, (
                details[6], details[2], 
                pickup["results"][0]['formatted_address'], 
                dropoff["results"][0]['formatted_address'], 
                details[3], details[4], details[5], 
                pickup["results"][0]["geometry"]["location"]["lat"], 
                pickup["results"][0]["geometry"]["location"]["lng"], 
                dropoff["results"][0]["geometry"]["location"]["lat"], 
                dropoff["results"][0]["geometry"]["location"]["lng"]
                ))
            db.commit()

            sql = ("select * from trip ORDER BY trip_id desc Limit 1;")
            cursor.execute(sql)
            result = cursor.fetchone()
            db.commit()

            return result["trip_id"]
        else:
            return "Invalid Pickup or Dropoff Street Address"
    
    except Exception as e:
        print("Error:", str(e))
        return "Invalid Pickup or Dropoff Street Address"

    finally:
        cursor.close()
        db.close()

# Verifies and updates a drive in the database
def updateDrive(details, db, gmaps_key):
    try:
        db.connect()
        cursor = db.cursor(pymysql.cursors.DictCursor)

        #Google Maps querie to confirm the input addresses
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

        #Checks if the input address is valid then updates the drive in the db
        if pickup_response.status_code == 200 and dropoff_response.status_code == 200:
            pickup = pickup_response.json()
            dropoff = dropoff_response.json()

            sql = (
                    "update trip set "
                    "trip_datetime = %s, "
                    "trip_from = %s, "
                    "trip_to = %s, "
                    "trip_from_lat = %s, "
                    "trip_from_long= %s, "
                    "trip_to_lat= %s, "
                    "trip_to_long = %s, "
                    "car_make = %s, "
                    "car_colour = %s, "
                    "car_rego = %s "
                    "WHERE trip_id = %s;" 
                )
            cursor.execute(sql, (details[2],
                pickup["results"][0]['formatted_address'],
                dropoff["results"][0]['formatted_address'],
                pickup["results"][0]["geometry"]["location"]["lat"], 
                pickup["results"][0]["geometry"]["location"]["lng"], 
                dropoff["results"][0]["geometry"]["location"]["lat"], 
                dropoff["results"][0]["geometry"]["location"]["lng"],
                details[3], details[4], details[5], details[6]))
            db.commit()

            return "Drive has been updated Sucessfully"
        else:
            return "Invalid Pickup or Dropoff Street Address"


    except Exception as e:
        print("Error:", str(e))
        return "Error"

    finally:
        cursor.close()
        db.close()
        
        
# Use this code snippet in your app.
# If you need more information about configurations or implementing the sample code, visit the AWS docs:
# https://aws.amazon.com/developer/language/python/

def get_secret():

    secret_name = "MyDynamoDBCredentials"
    region_name = "us-east-1"

    # Create a Secrets Manager client
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )

    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
    except ClientError as e:
        # For a list of exceptions thrown, see
        # https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html
        raise e

    secret = get_secret_value_response['SecretString']

    # Your code goes here.        