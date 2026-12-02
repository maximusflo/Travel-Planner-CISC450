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
            num_checked_bags AS "Checked Bags Allowed"
            FROM "FlightReservations" AS flights
            JOIN "Trips" AS trips ON (flights.trip_id = trips.trip_id)
            LEFT JOIN "AirlineNames" AS airlines ON (flights.airline_name_id = airlines.airline_name_id)
            WHERE trips.user_id = %s
            AND (flights.departure_ts - NOW()) < INTERVAL '24 hours'
            AND flights.departure_ts > NOW();
            """, (st.session_state.user_id,)).fetchall()
        st.table(flights)

        st.header("Hotel Check In")
        in_hotels = cursor.execute("""
            SELECT 
            COALESCE(hotelnames.name, hotels.other_hotel_name) AS "Hotel Name",
            check_in_ts AS "Check In",
            airport_code AS "Airport",
            locations.address_1 AS "Address 1",
            locations.address_2 AS "Address 2",
            locations.city AS "City",
            confirmation_code AS "Confirmation #"
            FROM "HotelReservations" AS hotels
            JOIN "Trips" AS trips ON (hotels.trip_id = trips.trip_id)
            LEFT JOIN "HotelNames" AS hotelnames ON (hotels.hotel_name_id = hotelnames.hotel_name_id)
            LEFT JOIN "Locations" AS locations ON (hotels.location_id = locations.location_id)
            WHERE trips.user_id = %s
            AND check_in_ts - NOW() < INTERVAL '24 hours' 
            AND check_in_ts > NOW();
            """, (st.session_state.user_id,)).fetchall()
        st.table(in_hotels)

        st.header("Hotel Check Out")
        out_hotels = cursor.execute("""
            SELECT 
            COALESCE(hotelnames.name, hotels.other_hotel_name) AS "Hotel Name",
            check_out_ts AS "Check Out",
            airport_code AS "Airport",
            locations.address_1 AS "Address 1",
            locations.address_2 AS "Address 2",
            locations.city AS "City",
            confirmation_code AS "Confirmation #"
            FROM "HotelReservations" AS hotels
            JOIN "Trips" AS trips ON (hotels.trip_id = trips.trip_id)
            LEFT JOIN "HotelNames" AS hotelnames ON (hotels.hotel_name_id = hotelnames.hotel_name_id)
            LEFT JOIN "Locations" AS locations ON (hotels.location_id = locations.location_id)
            WHERE trips.user_id = %s
            AND check_out_ts - NOW() < INTERVAL '24 hours' 
            AND check_out_ts > NOW();
            """, (st.session_state.user_id,)).fetchall()
        st.table(out_hotels)

        st.header("Car Rentals")


    with new_reservation:
        st.markdown("More information coming.")

cursor.close()
conn.close()