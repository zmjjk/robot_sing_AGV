#!/usr/bin/env python
# -*- coding: utf-8 -*-
# by guoxuan 2021/11/30
import os
import sys, os
import hashlib

from flask import *
from flask_login import (LoginManager, current_user, login_required,login_user, logout_user)
from wtforms.validators import DataRequired #数据库表单
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField  #  LoginForm定义了：文本字段、密码字段、勾选框字段和提交按钮字段
from flask_login import UserMixin # 用户User模型必须继承flask_login的UserMixin基类
from flask_login import LoginManager  # 登录管理
from flask_login import login_user
from flask_login.utils import logout_user
from user_authentication import Authentication   # 身份验证
from flask_login.utils import login_required   # 登录校验 


app = Flask(__name__)  # flask 初始化

###############################  用户管理  >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
############################  1 定义 User 类  >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
class User(UserMixin):  # User模型必须继承flask_login的UserMixin基类
    def __init__(self, username=None):
        self.username = username
        self.id = self.get_id()   #返回一个能唯一识别用户的，并能用于从 user_loader 回调中加载用户的 unicode
    
    def md5(self, password):  # 用户名密码数据库不能以明文密码进行存储，可通过摘要算法得到一个长度固定的数据块
        m = hashlib.md5()  # 获取一个md5加密算法对象
        m.update(password.encode("utf8"))  # 制定需要加密的字符串，要通过encode将字符串转码成二进制格式
        password = m.hexdigest()  # 获取加密后的16进制字符串
        return password
    
    def get_id(self):
        if self.username is not None:
            user_id = 1
            return user_id
    
    @staticmethod
    def get(user_id):
        if user_id ==1:
            return User("admin")

# 登录表单
class LoginForm(FlaskForm):
    username = StringField("username", validators=[DataRequired()])
    password = PasswordField("password", validators=[DataRequired()])
    username = BooleanField("remember me", default=False)

#<<<<<<<<<<<<<<<<<<<<<<<<<<<  1 定义 User 类  ##################################

# region User login
app.secret_key = os.urandom(24)
login_manager = LoginManager()
login_manager.session_protection = 'strong'
login_manager.login_view = 'login'
login_manager.init_app(app=app)

@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)

@app.route('/login', methods=['GET', 'POST'])
def login():
    print('login')
    form = LoginForm()
    print(form.validate_on_submit())
    print(form.username)
    print(form.password)
    if form.validate_on_submit():
        username = request.form.get('username', None)
        password = request.form.get('password', None)
        remember_me = request.form.get('remember_me', None)
        next = '/index'
        message = Authentication.authentication(username, password)
        print(message)
        if message['isvalid'] == True:
            user = User(message['username'])
            login_user(user, remember=remember_me)
            return redirect(next or "/index")
        else:
            flash('Invalid username or password')
    return render_template('pages/login/login.html', form=form)

@app.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user
    if session.get('was_once_logged_in'):
        del session['was_once_logged_in']
    return redirect('pages/login')

#<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<  用户管理  #######################################


###############################  模板  >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# from flask import render_template # render_template():模板渲染

@app.errorhandler(500)
def page_error(error):
    return render_template('pages/error/500_iframe.html'), 500

@app.errorhandler(404)
def page_error(error):
    return render_template('pages/error/404_iframe.html'), 404

@app.route('/', methods=['GET', 'POST'])
@login_required
def home():
    return render_template('index_iframe.html')

@app.route('/index', methods=['GET', 'POST'])
@login_required
def index():
    if request.method == 'GET':
        return render_template('iframe&index.html')

@app.route('/welcome', methods=['GET', 'POST'])
@login_required
def welcome():
    return render_template('pages/dashboard/welcome_iframe.html')

@app.route('/manual', methods=['GET', 'POST'])
@login_required
def control():
    return render_template('pages/manual/manual_iframe.html')

@app.route('/mission', methods=['GET', 'POST'])
@login_required
def mission():
    return render_template('pages/mission/misson.html')

@app.route('/map', methods=['GET', 'POST'])
@login_required
def map():
    return render_template('pages/map/map_iframe.html')

@app.route('/newMap', methods=['GET', 'POST'])
@login_required
def newMap():
    return render_template('pages/map/new_map_iframe.html')

#<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<  模板  #######################################



