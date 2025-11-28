from flask import Flask, request, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt  # Import Bcrypt for password hashing
from sqlalchemy.orm import class_mapper, ColumnProperty
from sqlalchemy.orm.attributes import InstrumentedAttribute
from sqlalchemy import func
from sqlalchemy import text
from sqlalchemy import Integer
import os
from werkzeug.security import generate_password_hash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from flask_cors import CORS 
import smtplib
import random
import base64
import os
import uuid
from flask_restful import Api
from datetime import datetime, timedelta
from textblob import TextBlob

import pymysql
pymysql.install_as_MySQLdb()

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://saipavantm:8595@10.109.2.210/waste'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'saipavan'
bcrypt = Bcrypt(app)

db = SQLAlchemy(app)

class UserDetails(db.Model):
    __tablename__ = 'userdetails'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    phone = db.Column(db.String(15), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    
    def __init__(self, name, email, phone, password):
        self.name = name
        self.email = email
        self.phone = phone
        self.password = generate_password_hash(password)  # Hash password
    
    def __repr__(self):
        return f'<User {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone
            # Don't include password in response
        }

@app.route('/register', methods=['POST'])
def register_user():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Validate required fields
        if not data or not all(k in data for k in ('name', 'email', 'phone', 'password')):
            return jsonify({
                'success': False,
                'message': 'Missing required fields: name, email, phone, password'
            }), 400
        
        # Check if user already exists
        existing_user = UserDetails.query.filter_by(email=data['email']).first()
        if existing_user:
            return jsonify({
                'success': False,
                'message': 'User with this email already exists'
            }), 409
        
        # Create new user
        new_user = UserDetails(
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            password=data['password']  # Will be hashed in __init__
        )
        
        # Add to database
        db.session.add(new_user)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'User registered successfully',
            'user': new_user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error creating user: {str(e)}'
        }), 500
    

@app.route('/login', methods=['POST'])
def login_user():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Validate required fields
        if not data or not all(k in data for k in ('email', 'password')):
            return jsonify({
                'success': False,
                'message': 'Missing required fields: email, password'
            }), 400
        
        # Find user by email
        user = UserDetails.query.filter_by(email=data['email']).first()
        
        if user and check_password_hash(user.password, data['password']):
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'user': user.to_dict()
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Invalid email or password'
            }), 401
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Login error: {str(e)}'
        }), 500



class Active(db.Model):
    __tablename__ = 'active'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mail = db.Column(db.String(150), nullable=False, unique=True)
    
    def __init__(self, mail):
        self.mail = mail
    
    def __repr__(self):
        return f'<ActiveUser {self.mail}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'mail': self.mail
        }
    

@app.route('/active', methods=['POST'])
def add_active_user():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Validate required fields
        if not data or 'mail' not in data:
            return jsonify({
                'success': False,
                'message': 'Missing required field: mail'
            }), 400
        
        # Check if user is already active
        existing_active = Active.query.filter_by(mail=data['mail']).first()
        if existing_active:
            return jsonify({
                'success': True,
                'message': 'User already active',
                'user': existing_active.to_dict()
            }), 200
        
        # Add new active user
        new_active = Active(mail=data['mail'])
        
        # Add to database
        db.session.add(new_active)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'User added to active list',
            'user': new_active.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error adding active user: {str(e)}'
        }), 500


@app.route('/active/last', methods=['GET'])
def get_last_active_user():
    try:
        # Get the last active user (most recent entry by ID)
        last_active = Active.query.order_by(Active.id.desc()).first()
        
        if not last_active:
            return jsonify({
                'success': False,
                'message': 'No active users found'
            }), 404
        
        # Get user name from UserDetails table
        user_details = UserDetails.query.filter_by(email=last_active.mail).first()
        
        if not user_details:
            return jsonify({
                'success': False,
                'message': 'User details not found'
            }), 404
        
        return jsonify({
            'success': True,
            'mail': last_active.mail,
            'name': user_details.name
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500


@app.route('/active/last/details', methods=['GET'])
def get_last_active_user_details():
    try:
        # Get the last active user (most recent entry by ID)
        last_active = Active.query.order_by(Active.id.desc()).first()
        
        if not last_active:
            return jsonify({
                'success': False,
                'message': 'No active users found'
            }), 404
        
        # Get complete user details from UserDetails table
        user_details = UserDetails.query.filter_by(email=last_active.mail).first()
        
        if not user_details:
            return jsonify({
                'success': False,
                'message': 'User details not found'
            }), 404
        
        # Return complete user profile
        return jsonify({
            'success': True,
            'user': {
                'id': user_details.id,
                'name': user_details.name,
                'email': user_details.email,
                'phone': user_details.phone
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500



@app.route('/user/update', methods=['PUT'])
def update_user():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Validate required fields
        if not data or 'id' not in data:
            return jsonify({
                'success': False,
                'message': 'Missing required field: id'
            }), 400
        
        # Find user by ID
        user = UserDetails.query.get(data['id'])
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        # Update user fields if provided
        if 'name' in data:
            user.name = data['name']
        if 'email' in data:
            # Check if email is already taken by another user
            existing_user = UserDetails.query.filter(
                UserDetails.email == data['email'],
                UserDetails.id != data['id']
            ).first()
            if existing_user:
                return jsonify({
                    'success': False,
                    'message': 'Email already exists'
                }), 409
            user.email = data['email']
        if 'phone' in data:
            user.phone = data['phone']
        
        # Save changes
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error updating profile: {str(e)}'
        }), 500



@app.route('/user/change-password', methods=['PUT'])
def change_password():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Validate required fields
        if not data or not all(k in data for k in ('email', 'current_password', 'new_password')):
            return jsonify({
                'success': False,
                'message': 'Missing required fields: email, current_password, new_password'
            }), 400
        
        # Find user by email
        user = UserDetails.query.filter_by(email=data['email']).first()
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        # Verify current password
        if not check_password_hash(user.password, data['current_password']):
            return jsonify({
                'success': False,
                'message': 'Current password is incorrect'
            }), 401
        
        # Update password with new hashed password
        user.password = generate_password_hash(data['new_password'])
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Password updated successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error changing password: {str(e)}'
        }), 500












if __name__ == '__main__':
    app.run(debug=True,host='0.0.0.0',port=5000)