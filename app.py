import streamlit as st
import psycopg
from psycopg.rows import dict_row
import os
import auth
from dotenv import load_dotenv

load_dotenv(override=True)

db_passw = os.getenv("DB_PASSWORD")

conn = psycopg.connect(f"postgresql://postgres.enxuoecxcsnlkyzhtdvz:{db_passw}@aws-1-us-east-1.pooler.supabase.com:5432/postgres", row_factory=dict_row)
cursor = conn.cursor()

st.title("3M Travel Planner", anchor=False)

if "user_id" not in st.session_state:
    login_tab, register_tab = st.tabs(["Login", "Create Account"])

    with login_tab:
        auth.login(cursor, conn)

    with register_tab:
        auth.register(cursor, conn)

else:
    with st.sidebar:
        st.markdown(f"Welcome, {st.session_state.name}")
        st.markdown(f"User ID: {st.session_state.user_id}")
        if st.button("Logout"):
            cursor.close()
            conn.close()
            auth.logout()

    home, new_reservation = st.tabs(["Home", "Enter Reservations"])

    with home:
        st.title("Your Upcoming Reservations")
        st.header("Flights")
        # TODO remove comments in SQL statement below
        flights = cursor.execute("""
            SELECT 
            COALESCE(airlines.name, flights.other_airline_name) AS "Airline",
            departure_ts AS "Departure",
            departure_airport_code AS "Departure Airport",
            arrival_ts AS "Arrival",
            arrival_airport_code AS "Arrival Airport",
            confirmation_code AS "Confirmation #",
            seat AS "Seat",
            estimated_duration AS "Duration",
            carry_on_allowed AS "Carry On Allowed?",
            num_checked_bags AS "Checked Bags Allowed",
            FROM "FlightReservations" AS flights
            JOIN "Trips" AS trips ON (flights.trip_id = trips.trip_id)
            LEFT JOIN "AirlineNames" AS airlines ON (flights.airline_name_id = airlines.airline_name_id)
            WHERE trips.user_id = %s;
            -- AND (flights.departure_ts - NOW()) < INTERVAL '24 hours'
            -- AND flights.departure_ts > NOW()
            """, (st.session_state.user_id,)).fetchall()
        st.table(flights)


        # display upcoming hotel reservations
        st.header("Hotels")

        # display upcoming car rental reservations
        st.header("Car Rentals")


    with new_reservation:
        st.markdown("More information coming.")

cursor.close()
conn.close()