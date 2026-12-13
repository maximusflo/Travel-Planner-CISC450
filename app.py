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

st.set_page_config(page_title='3M Travel Planner')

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

    st.set_page_config(layout='wide')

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
            TO_CHAR(estimated_duration, 'HH24"h" MI"m"') AS "Duration",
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

        trips = cursor.execute('SELECT * FROM "Trips" WHERE user_id = %s;', (st.session_state.user_id,)).fetchall()
        trip_options = {row["name"]: row["trip_id"] for row in trips}

        st.table(data=[{"ID": str(row["trip_id"]), 
                        "Trip Name": row["name"], 
                        "City": row["city"], 
                        "State/Province": row["state_province"], 
                        "Country": row["country"]} 
            for row in trips])

        with st.popover("Add trip"):
            with st.container(horizontal=True):
                trip_name = st.text_input("Trip name*").strip()
                city_name = st.text_input("City").strip() or None
                state_prov = st.text_input("State/Province").strip() or None
                country_name = st.text_input("Country*").strip()

            if st.button("Save trip"):
                if not all ([trip_name, country_name]):
                    st.error("Complete all required fields.")
                else:
                    cursor.execute("""
                        INSERT INTO "Trips" (user_id, name, city, state_province, country)
                        SELECT %s, %s, %s, %s, %s;
                    """, (st.session_state.user_id, trip_name, city_name, state_prov, country_name))
                    conn.commit()
                    st.toast("Trip added!")
                    st.rerun()

        st.space()

        selectedtrip = st.selectbox("Filter Reservations by Trip", options=trip_options, placeholder="All trips", index=None, key="trip_filter", width=250)
        selected_trip_id = trip_options[selectedtrip] if selectedtrip is not None else None

        airports = cursor.execute('SELECT * FROM "Airports" ORDER BY name;').fetchall()
        airport_options = {row["name"].strip(): row["airport_code"] for row in airports}

        # flights
        st.header("Flights", anchor=False)

        flight_reservations = cursor.execute("""
            SELECT
            trips.name AS "Trip Name",
            COALESCE(airlines.name, flights.other_airline_name) AS "Airline",
            flights.flight_number AS "Flight #",
            flights.departure_airport_code AS "Departure Airport",
            flights.arrival_airport_code AS "Arrival Airport",
            flights.departure_ts AS "Departure Time"
            FROM "FlightReservations" AS flights
            JOIN "Trips" AS trips ON (flights.trip_id = trips.trip_id)
            LEFT JOIN "AirlineNames" AS airlines ON (flights.airline_name_id = airlines.airline_name_id)
            WHERE trips.user_id = %s
            AND (%s::int IS NULL OR trips.trip_id = %s)
            ORDER BY flights.departure_ts;
            """, (st.session_state.user_id, selected_trip_id, selected_trip_id)).fetchall()

        st.table(flight_reservations)

        with st.popover("Add flight"):
            airlines = cursor.execute('SELECT * FROM "AirlineNames" ORDER BY name;').fetchall()
            airline_options = {row["name"]: row["airline_name_id"] for row in airlines}
            airline_options["Other"] = None

            trip = st.selectbox("Trip*", options=trip_options, index=None, key="flight_trip")
            trip_id = trip_options[trip] if trip is not None else None

            airline_name = st.selectbox(label="Airline*", options=airline_options, index=None)
            other_airline_name = st.text_input("Other Airline Name*").strip() if airline_name == "Other" else None
            airline_name_id = airline_options[airline_name] if airline_name is not None else None

            flight_no = st.number_input(label="Flight Number", min_value=0, step=1, value=None)

            departure_airport = st.selectbox(label="Departure Airport*", options=sorted(airport_options), index=None)
            departure_ts = st.datetime_input("Departure Time*", value=None)
            departure_airport_code = airport_options[departure_airport] if departure_airport is not None else None

            arrival_airport = st.selectbox(label="Arrival Airport*", options=sorted(airport_options), index=None)
            arrival_ts = st.datetime_input("Arrival Time*", value=None)
            arrival_airport_code = airport_options[arrival_airport] if arrival_airport is not None else None

            with st.container(horizontal=True, border=True):
                hours = st.number_input("Duration (hours)", min_value=0, step=1)
                mins = st.number_input("Duration (mins)", min_value=0, max_value=59, step=1)
                estimated_duration = timedelta(hours=hours, minutes=mins) if hours or mins else None

            confirmation_code = st.text_input("Confirmation Code", key="flight_code").strip() or None
            seat = st.text_input("Seat").strip() or None
            num_checked_bags = st.number_input(label="Checked Bags", min_value=0, step=1)
            carry_on_allowed = st.checkbox("Carry-on Allowed")

            if st.button("Save flight"):
                if None in (trip_id, airline_name, departure_ts, departure_airport_code, arrival_ts, arrival_airport_code):
                    st.error("Complete all required fields.")
                elif airline_name == "Other" and not other_airline_name:
                    st.error("Enter other airline name.")
                elif departure_airport_code == arrival_airport_code:
                    st.error("Departure and arrival airports must be different.")
                else:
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

        hotel_reservations = cursor.execute("""
            SELECT
            trips.name AS "Trip Name",
            COALESCE(hotelnames.name, hotels.other_hotel_name) AS "Hotel Name",
            COALESCE(locations.city, hotels.airport_code) AS "Location",
            hotels.check_in_ts AS "Check In",
            hotels.check_out_ts AS "Check Out",
            hotels.confirmation_code AS "Confirmation #"
            FROM "HotelReservations" AS hotels
            JOIN "Trips" AS trips ON (hotels.trip_id = trips.trip_id)
            LEFT JOIN "HotelNames" AS hotelnames ON (hotels.hotel_name_id = hotelnames.hotel_name_id)
            LEFT JOIN "Locations" AS locations ON (hotels.location_id = locations.location_id)
            WHERE trips.user_id = %s
            AND (%s::int IS NULL OR trips.trip_id = %s)
            ORDER BY hotels.check_in_ts;
            """, (st.session_state.user_id, selected_trip_id, selected_trip_id)).fetchall()

        st.table(hotel_reservations)

        with st.popover("Add hotel"):
            hotels = cursor.execute('SELECT * FROM "HotelNames" ORDER BY name;').fetchall()
            hotel_options = {row["name"]: row["hotel_name_id"] for row in hotels}
            hotel_options["Other"] = None

            trip = st.selectbox("Trip*", options=trip_options, index=None, key="hotel_trip")
            trip_id = trip_options[trip] if trip is not None else None

            hotel_name = st.selectbox("Hotel*", options=hotel_options, index=None)
            other_hotel_name = st.text_input("Other Hotel Name*").strip() if hotel_name == "Other" else None
            hotel_name_id = hotel_options[hotel_name] if hotel_name is not None else None

            check_in_ts = st.datetime_input("Check-In Time*", value=None)
            check_out_ts = st.datetime_input("Check-Out Time*", value=None)

            confirmation_code = st.text_input("Confirmation Code", key ="hotel_code").strip() or None
            room_number = st.text_input("Room Number").strip() or None

            location_id = None
            airport_code = None

            located_in_airport = st.checkbox("Located in Airport")

            if located_in_airport:
                hotel_airport = st.selectbox("Airport", options=sorted(airport_options), index=None)
                airport_code = airport_options[hotel_airport] if hotel_airport is not None else None
            else:
                address_1 = st.text_input("Address 1", key="address_1_hotel").strip() or None
                address_2 = st.text_input("Address 2", key="address_2_hotel").strip() or None
                city = st.text_input("City", key="city_hotel").strip() or None
                state_province = st.text_input("State/Province", key="state_prov_hotel").strip() or None
                zip_code = st.text_input("Zip Code").strip() or None
                country = st.text_input("Country", key="country_hotel").strip() or None


            if st.button("Save hotel"):
                if None in (trip_id, hotel_name, check_in_ts, check_out_ts):
                    st.error("Complete all required fields.")
                elif hotel_name == "Other" and not other_hotel_name:
                    st.error("Enter other hotel name.")
                elif check_out_ts <= check_in_ts:
                    st.error("Check-out must be after check-in.")
                elif located_in_airport and airport_code is None:
                    st.error("Select an airport.")
                else:
                    if not located_in_airport and any ([address_1, address_2, city, state_province, zip_code, country]):
                        location_id = cursor.execute("""
                            INSERT INTO "Locations" (address_1, address_2, city, state_province, zip, country)
                            SELECT %s, %s, %s, %s, %s, %s
                            RETURNING location_id;
                        """, (address_1, address_2, city, state_province, zip_code, country)).fetchone()["location_id"]

                    cursor.execute("""
                        INSERT INTO "HotelReservations" (
                            trip_id, hotel_name_id, other_hotel_name, check_in_ts, check_out_ts, 
                            confirmation_code, room_number, location_id, airport_code)
                        SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s;
                    """, (trip_id, hotel_name_id, other_hotel_name, check_in_ts, check_out_ts, 
                          confirmation_code, room_number, location_id, airport_code))
                    conn.commit()
                    st.toast("Hotel added!")
                    st.rerun()

        # car reservations
        st.header("Car Reservations", anchor=False)

        car_reservations = cursor.execute("""
            SELECT
            trips.name AS "Trip Name",
            COALESCE(carnames.name, cars.other_car_rental_name) AS "Rental Company",
            COALESCE(pickup.city, cars.pickup_airport_code) AS "Pickup Location",
            COALESCE(dropoff.city, cars.drop_off_airport_code) AS "Drop Off Location",
            cars.pickup_ts AS "Pickup Time",
            cars.drop_off_ts AS "Drop Off Time"
            FROM "CarReservations" AS cars
            JOIN "Trips" AS trips ON (cars.trip_id = trips.trip_id)
            LEFT JOIN "CarRentalNames" AS carnames ON (cars.car_rental_name_id = carnames.car_rental_name_id)
            LEFT JOIN "Locations" AS pickup ON (cars.pickup_location_id = pickup.location_id)
            LEFT JOIN "Locations" AS dropoff ON (cars.drop_off_location_id = dropoff.location_id)
            WHERE trips.user_id = %s
            AND (%s::int IS NULL OR trips.trip_id = %s)
            ORDER BY cars.pickup_ts;
            """, (st.session_state.user_id, selected_trip_id, selected_trip_id)).fetchall()

        st.table(car_reservations)

        with st.popover("Add car"):
            rentals = cursor.execute('SELECT * FROM "CarRentalNames" ORDER BY name;').fetchall()
            rental_options = {row["name"]: row["car_rental_name_id"] for row in rentals}
            rental_options["Other"] = None

            trip = st.selectbox("Trip*", options=trip_options, index=None, key="car_trip")
            trip_id = trip_options[trip] if trip is not None else None

            car_rental_name = st.selectbox("Rental Company*", options=rental_options, index=None)
            other_car_rental_name = st.text_input("Other Rental Name*").strip() if car_rental_name == "Other" else None
            car_rental_name_id = rental_options[car_rental_name] if car_rental_name is not None else None

            confirmation_code = st.text_input("Confirmation Code", key="car_code").strip() or None

            pickup_location_id = None
            pickup_airport_code = None
            drop_off_location_id = None
            drop_off_airport_code = None

            with st.container(border=True):
                pickup_ts = st.datetime_input("Pick Up Time*", value=None)

                pickup_at_airport = st.checkbox("Pick Up at Airport")

                if pickup_at_airport:
                    pickup_airport = st.selectbox("Pick Up Airport*", options=sorted(airport_options), index=None)
                    pickup_airport_code = airport_options[pickup_airport] if pickup_airport is not None else None
                else:
                    pickup_address_1 = st.text_input("Address 1", key="address_1_pickup").strip() or None
                    pickup_address_2 = st.text_input("Address 2", key="address_2_pickup").strip() or None
                    pickup_city = st.text_input("City", key="city_pickup").strip() or None
                    pickup_state_province = st.text_input("State/Province", key="state_prov_pickup").strip() or None
                    pickup_zip_code = st.text_input("Zip Code", key="zip_pickup").strip() or None
                    pickup_country = st.text_input("Country", key="country_pickup").strip() or None

            with st.container(border=True):
                drop_off_ts = st.datetime_input("Drop Off Time*", value=None)
                
                drop_off_at_airport = st.checkbox("Drop Off at Airport")

                if drop_off_at_airport:
                    drop_off_airport = st.selectbox("Drop Off Airport*", options=sorted(airport_options), index=None)
                    drop_off_airport_code = airport_options[drop_off_airport] if drop_off_airport is not None else None
                else:
                    drop_off_address_1 = st.text_input("Address 1", key="address_1_drop_off").strip() or None
                    drop_off_address_2 = st.text_input("Address 2", key="address_2_drop_off").strip() or None
                    drop_off_city = st.text_input("City", key="city_drop_off").strip() or None
                    drop_off_state_province = st.text_input("State/Province", key="state_prov_drop_off").strip() or None
                    drop_off_zip_code = st.text_input("Zip Code", key="zip_drop_off").strip() or None
                    drop_off_country = st.text_input("Country", key="country_drop_off").strip() or None

            if st.button("Save car"):
                if None in (trip_id, car_rental_name, pickup_ts, drop_off_ts):
                    st.error("Complete all required fields.")
                elif car_rental_name == "Other" and not other_car_rental_name:
                    st.error("Enter other rental company name.")
                elif drop_off_ts <= pickup_ts:
                    st.error("Drop off must be after pick up.")
                elif pickup_at_airport and pickup_airport_code is None:
                    st.error("Select a pick up airport.")
                elif drop_off_at_airport and drop_off_airport_code is None:
                    st.error("Select a drop off airport.")
                else:
                    if not pickup_at_airport and any ([pickup_address_1, pickup_address_2, pickup_city, pickup_state_province, pickup_zip_code, pickup_country]):
                        pickup_location_id = cursor.execute("""
                            INSERT INTO "Locations" (address_1, address_2, city, state_province, zip, country)
                            SELECT %s, %s, %s, %s, %s, %s
                            RETURNING location_id;
                        """, (pickup_address_1, pickup_address_2, pickup_city, pickup_state_province, pickup_zip_code, pickup_country)).fetchone()["location_id"]
                    if not drop_off_at_airport and any ([drop_off_address_1, drop_off_address_2, drop_off_city, drop_off_state_province, drop_off_zip_code, drop_off_country]):
                        drop_off_location_id = cursor.execute("""
                            INSERT INTO "Locations" (address_1, address_2, city, state_province, zip, country)
                            SELECT %s, %s, %s, %s, %s, %s
                            RETURNING location_id;
                        """, (drop_off_address_1, drop_off_address_2, drop_off_city, drop_off_state_province, drop_off_zip_code, drop_off_country)).fetchone()["location_id"]
                    cursor.execute("""
                        INSERT INTO "CarReservations" (
                            trip_id, car_rental_name_id, other_car_rental_name, confirmation_code, 
                            pickup_ts, pickup_airport_code, pickup_location_id, drop_off_ts, 
                            drop_off_airport_code, drop_off_location_id)
                        SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s, %s;
                    """, (trip_id, car_rental_name_id, other_car_rental_name, confirmation_code, 
                          pickup_ts, pickup_airport_code, pickup_location_id, drop_off_ts, 
                          drop_off_airport_code, drop_off_location_id))
                    conn.commit()
                    st.toast("Rental car added!")
                    st.rerun()
cursor.close()
conn.close()
