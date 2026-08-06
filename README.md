# Advanced Student Management System

A modern **Student Management System** built with **Flask** and **SQLite**, featuring a premium glassmorphism user interface, student records management, attendance tracking, marks management, course management, reports, feedback, and secure authentication.

---

## Features

### Authentication

* Secure admin login
* Password hashing using Werkzeug
* Session-based authentication
* Protected routes
* Logout functionality

### Dashboard

* Animated statistics cards
* Student count overview
* Attendance summary
* Interactive Chart.js graphs
* Recent activity section

### Student Management

* Add new students
* Edit student information
* Delete students
* View complete student profiles
* Upload student photos
* Search and filter students

### Attendance Management

* Daily attendance marking
* Present/Absent status
* Attendance history
* Monthly attendance reports
* Attendance percentage calculation

### Marks Management

* Add student marks
* Update marks
* Delete marks
* Automatic grade calculation
* Subject-wise records

### Course Management

* Add courses
* Edit course details
* Delete courses
* Student count per course

### Reports

* Comprehensive student reports
* Attendance summary
* Marks summary
* Grade calculation
* Print-friendly report page

### Feedback

* Contact/feedback form
* Store feedback messages
* Delete feedback entries

---

## Technologies Used

* Python 3
* Flask
* SQLite
* HTML5
* CSS3
* JavaScript
* Bootstrap 5
* Chart.js
* Jinja2

---

## Project Structure

```text
student-management-system/
│
├── app.py
├── schema.sql
├── requirements.txt
├── student_management.db
├── uploads/
│
├── static/
│   ├── css/
│   ├── js/
│   └── uploads/
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── students.html
│   ├── attendance.html
│   ├── marks.html
│   ├── courses.html
│   ├── reports.html
│   └── feedback.html
│
└── README.md
```

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd student-management-system
```

### 2. Create a virtual environment (Optional)

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

Open your browser and visit:

```
http://127.0.0.1:5000
```

---

## Default Login

| Username | Password |
| -------- | -------- |
| admin    | admin123 |

The administrator account is automatically created when the database is initialized for the first time.

---

## Database

The application uses **SQLite**.

Database file:

```
student_management.db
```

The database is automatically created and initialized on first launch.

---

## Main Modules

* Dashboard
* Student Management
* Attendance
* Marks
* Courses
* Reports
* Feedback
* Authentication

---

## Security Features

* Password hashing
* Session authentication
* Protected routes
* Input validation
* SQL parameterized queries
* Secure login/logout

---

## Future Enhancements

* Role-based access control
* Student login portal
* Faculty login
* Email notifications
* SMS integration
* Excel export
* PDF report generation
* REST API
* Docker support
* Cloud deployment

---

## Requirements

See `requirements.txt` for the complete list of Python packages.


Built using **Python, Flask, SQLite, Bootstrap, Chart.js, HTML, CSS, and JavaScript**.
