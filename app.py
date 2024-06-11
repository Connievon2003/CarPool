from flask import Flask, render_template, flash, redirect, request, url_for, session

app = Flask(__name__)

@app.route('/')
@app.route('/index', methods=['GET', 'POST'])
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Handle login logic here
        # Example: Check credentials and set session variables
        username = request.form['username']
        password = request.form['password']
        # Placeholder login logic
        if username == 'admin' and password == 'password':
            session['username'] = username
            flash('Login successful!')
            return redirect(url_for('index'))
        else:
            flash('Login failed. Invalid username or password.')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Handle registration logic here
        # Example: Save user to database
        username = request.form['username']
        password = request.form['password']
        # Placeholder registration logic
        flash('Registration successful!')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/search_rides', methods=['POST'])
def search_rides():
    # Handle search logic here
    pickup = request.form['pickup']
    dropoff = request.form['dropoff']
    preferred_date = request.form['preferred_date']
    # Placeholder search logic
    flash('Search results for rides will be displayed here.')
    return redirect(url_for('index'))

@app.route('/about_us')
def about_us():
    return render_template('about_us.html')

@app.route('/how_to_use')
def how_to_use():
    return render_template('how_to_use.html')

if __name__ == '__main__':
    app.run(debug=True)

