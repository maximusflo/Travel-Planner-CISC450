import streamlit as st
import psycopg
import os
from dotenv import load_dotenv

load_dotenv(override=True)

db_passw = os.getenv("DB_PASSWORD")

conn = psycopg.connect(f"postgresql://postgres.enxuoecxcsnlkyzhtdvz:{db_passw}@aws-1-us-east-1.pooler.supabase.com:5432/postgres")
cursor = conn.cursor()

st.title("3M Travel Planner", anchor=False)

tab1, tab2 = st.tabs(["Tab1", "Tab2"])

with tab1:
    st.markdown("By Marek, Michael, Max")

    # testing queries
    user1 = cursor.execute('SELECT name FROM "Users" WHERE user_id=123;').fetchone()
    user2 = cursor.execute('SELECT name FROM "Users" WHERE user_id=487;').fetchone()

    st.write(f"user_id 123: {user1[0]}")
    st.write(f"user_id 487: {user2[0]}")

with tab2:
    st.markdown("More information coming.")

cursor.close()
conn.close()