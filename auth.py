import streamlit as st
import bcrypt
import random

def login(cursor, conn):
    email = st.text_input("Email", key="login_email").strip().lower()
    password = st.text_input("Password", type="password", key="login_password")

    if st.button("Login"):
        user = cursor.execute(
            'SELECT user_id, name, password FROM "Users" WHERE email=%s;',
            (email,)
        ).fetchone()

        if user and bcrypt.checkpw(password.encode(), user[2].encode()):
            st.session_state.user_id = user[0]
            st.session_state.name = user[1]
            cursor.close()
            conn.close()
            st.rerun()
        else:
            st.error("Invalid email or password")

def logout():
    st.session_state.clear()
    st.rerun()

def register(cursor, conn):
    name = st.text_input("Name")
    email = st.text_input("Email", key="register_email").strip().lower()
    password = st.text_input("Password", type="password", key="register_password")

    if st.button("Create Account"):
        if not name or not email or not password:
            st.error("Please fill out all fields.")
            return

        if cursor.execute('SELECT 1 FROM "Users" WHERE email=%s;', (email,)).fetchone():
            st.error("An account with this email already exists.")
            return

        user_id = random.randint(100000, 999999)

        while cursor.execute('SELECT 1 FROM "Users" WHERE user_id=%s;', (user_id,)).fetchone():
            user_id = random.randint(100000, 999999)

        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

        cursor.execute('INSERT INTO "Users" (user_id, name, email, password) VALUES (%s, %s, %s, %s);',
            (user_id, name, email, hashed))

        conn.commit()
        st.success("Account created! You can now log in.")