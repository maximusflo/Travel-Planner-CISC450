import streamlit as st
import psycopg
from psycopg.rows import dict_row
import os
import auth
from dotenv import load_dotenv
from datetime import timedelta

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
        st.title("Your Upcoming Reservations", anchor=False)
        st.caption("(in the next 48 hours)")

        st.header("Flights", anchor=False)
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
            AND (flights.departure_ts - NOW()) < INTERVAL '48 hours'
            AND flights.departure_ts > NOW();
            """, (st.session_state.user_id,)).fetchall()
        st.table(flights)

        st.header("Hotel Check In", anchor=False)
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
            AND check_in_ts - NOW() < INTERVAL '48 hours' 
            AND check_in_ts > NOW();
            """, (st.session_state.user_id,)).fetchall()
        st.table(in_hotels)

        st.header("Hotel Check Out", anchor=False)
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
            AND check_out_ts - NOW() < INTERVAL '48 hours' 
            AND check_out_ts > NOW();
            """, (st.session_state.user_id,)).fetchall()
        st.table(out_hotels)

        st.header("Car Rental Pickup", anchor=False)
        pickup_cars = cursor.execute("""
        SELECT 
        COALESCE(carnames.name, cars.other_car_rental_name) AS "Rental Company",
        pickup_ts AS "Pickup Time",
        pickup_airport_code AS "Airport",
        locations.address_1 AS "Address 1",
        locations.address_2 AS "Address 2",
        locations.city AS "City",
        confirmation_code AS "Confirmation #"
        FROM "CarReservations" AS cars
        JOIN "Trips" AS trips ON (cars.trip_id = trips.trip_id)
        LEFT JOIN "CarRentalNames" AS carnames ON (cars.car_rental_name_id = carnames.car_rental_name_id)
        LEFT JOIN "Locations" AS locations ON (cars.pickup_location_id = locations.location_id)
        WHERE trips.user_id = %s
        AND pickup_ts - NOW() < INTERVAL '48 hours' 
        AND pickup_ts > NOW();
        """, (st.session_state.user_id,)).fetchall()
        st.table(pickup_cars)

        st.header("Car Rental Return", anchor=False)
        return_cars = cursor.execute("""
        SELECT 
        COALESCE(carnames.name, cars.other_car_rental_name) AS "Rental Company",
        drop_off_ts AS "Drop Off Time",
        drop_off_airport_code AS "Airport",
        locations.address_1 AS "Address 1",
        locations.address_2 AS "Address 2",
        locations.city AS "City",
        confirmation_code AS "Confirmation #"
        FROM "CarReservations" AS cars
        JOIN "Trips" AS trips ON (cars.trip_id = trips.trip_id)
        LEFT JOIN "CarRentalNames" AS carnames ON (cars.car_rental_name_id = carnames.car_rental_name_id)
        LEFT JOIN "Locations" AS locations ON (cars.drop_off_location_id = locations.location_id)
        WHERE trips.user_id = %s
        AND drop_off_ts - NOW() < INTERVAL '48 hours' 
        AND drop_off_ts > NOW();
        """, (st.session_state.user_id,)).fetchall()
        st.table(return_cars)

    # second tab
    with new_reservation:

        # trips
        st.header("Trips", anchor=False)
        st.markdown("trips table here")
        with st.popover("Add trip"):
            with st.container(horizontal=True):
                trip_name = st.text_input("Trip name*")
                city_name = st.text_input("City")
                state_prov = st.text_input("State/Province")
                country_name = st.text_input("Country*")

            if st.button("Save trip"):
                if not all ([trip_name.strip(), country_name.strip()]):
                    st.error("Complete all requried fields.")
                else:
                    cursor.execute("""
                        INSERT INTO "Trips" (user_id, name, city, state_province, country)
                        SELECT %s, %s, %s, %s, %s;
                    """, (st.session_state.user_id, trip_name, city_name, state_prov, country_name))
                    conn.commit()
                    st.toast("Trip added!")
                    st.rerun()

        # flights
        st.header("Flights", anchor=False)
        with st.popover("Add flight"):
            airlines = cursor.execute('SELECT * FROM "AirlineNames" ORDER BY name;').fetchall()
            airline_options = {row["name"]: row["airline_name_id"] for row in airlines}

            airports = cursor.execute('SELECT * FROM "Airports" ORDER BY name;').fetchall()
            airport_options = {row["name"]: row["airport_code"] for row in airports}
            airline_options["Other"] = None

            trips = cursor.execute('SELECT * FROM "Trips" WHERE user_id = %s;', (st.session_state.user_id,)).fetchall()
            trip_options = {row["name"]: row["trip_id"] for row in trips}

            trip = st.selectbox("Trip*", options=trip_options, index=None)
            trip_id = trip_options[trip] if trip is not None else None

            airline_name = st.selectbox(label="Airline*", options=airline_options, index=None)
            other_airline_name = (st.text_input("Other AirlineName*") if airline_name == "Other" else None)
            airline_name_id = airline_options[airline_name] if airline_name is not None else None
            flight_no = st.number_input(label="Flight Number", min_value=0, step=1)

            departure_airport = st.selectbox(label="Departure Airport*", options=airport_options, index=None)
            departure_ts = st.datetime_input("Depature Time")
            departure_airport_code = airport_options[departure_airport] if departure_airport is not None else None

            arrival_airport = st.selectbox(label="Arrival Airport*", options=airport_options, index=None)
            arrival_ts = st.datetime_input("Arrival Time")
            arrival_airport_code = airport_options[arrival_airport] if arrival_airport is not None else None

            with st.container(horizontal=True, border=True):
                hours = st.number_input("Duration (hours)", min_value=0, step=1)
                mins = st.number_input("Duration (mins)", min_value=0, max_value=59, step=1)
                estimated_duration = timedelta(hours=hours, minutes=mins)

            confirmation_code = st.text_input("Confirmation Code")
            seat = st.text_input("Seat")
            carry_on_allowed = st.checkbox("Carry-on Allowed")
            num_checked_bags = st.number_input(label="Checked Bags", min_value=0, step=1)

            if st.button("Save flight"):
                if None in (trip_id, airline_name, departure_airport_code, arrival_airport_code):
                    st.error("Complete all required fields.")
                elif airline_name == "Other" and not other_airline_name.strip():
                    st.error("Enter other airline name.")
                else:
                    st.markdown(f"{trip_id}, {airline_name_id}, {other_airline_name}, {flight_no}, {departure_ts}, {departure_airport_code}, {arrival_ts}, {arrival_airport_code}, {confirmation_code}, {seat}, {estimated_duration}, {carry_on_allowed}, {num_checked_bags}")
                    cursor.execute("""
                        INSERT INTO "FlightReservations" (
                            trip_id, airline_name_id, other_airline_name, flight_number, departure_ts, 
                            departure_airport_code, arrival_ts, arrival_airport_code, confirmation_code, 
                            seat, estimated_duration, carry_on_allowed, num_checked_bags)
                        SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s;
                    """, (trip_id, airline_name_id, other_airline_name, flight_no, departure_ts, 
                          departure_airport_code, arrival_ts, arrival_airport_code, confirmation_code, 
                          seat, estimated_duration, carry_on_allowed, num_checked_bags))
                    conn.commit()
                    st.toast("Flight added!")
                    st.rerun()

        # hotel reservations
        st.header("Hotel Reservations", anchor=False)
        with st.popover("Add hotel"):
            with st.container(horizontal=True):
                st.text("placeholder")

            if st.button("Save hotel"):
                st.markdown("placeholder for SQL")

        # car reservations
        st.header("Car Reservations", anchor=False)
        with st.popover("Add car"):
            with st.container(horizontal=True):
                st.text("placeholder")

            if st.button("Save car"):
                st.markdown("placeholder for SQL")

cursor.close()
conn.close()
