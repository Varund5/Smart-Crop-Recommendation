
import streamlit as st
import pandas as pd
import joblib
import json
import re
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from supabase import create_client

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Smart Crop Recommendation",
    page_icon="🌱",
    layout="wide"
)

# ==================================================
# INDIA STATES
# ==================================================

INDIAN_STATES = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal"
]


def normalize_name(name):
    """Normalize names for matching."""
    return re.sub(
        r"[^a-z]",
        "",
        str(name).lower()
    )


# ==================================================
# INDIAN STATE AND DISTRICT DIRECTORY
# ==================================================

@st.cache_data(ttl=86400)
def get_state_district_data():
    """
    Load the Indian state/district directory from a public static
    JSON file. This replaces the blocked LGD API.
    """
    url = (
        "https://raw.githubusercontent.com/"
        "codingmation/indian-states-districts/main/data/"
        "india_states_districts.min.json"
    )

    request = Request(
        url,
        headers={"User-Agent": "SmartCropRecommendation/1.0"}
    )

    with urlopen(request, timeout=25) as response:
        payload = json.loads(response.read().decode("utf-8"))

    records = payload.get("states", []) if isinstance(payload, dict) else payload

    if not isinstance(records, list):
        raise ValueError("The state directory has an unexpected format.")

    wanted_states = {
        normalize_name(name): name
        for name in INDIAN_STATES
    }

    directory = {}

    for record in records:
        if not isinstance(record, dict):
            continue

        state_name = (
            record.get("name")
            or record.get("state")
            or record.get("stateName")
            or record.get("state_name")
        )

        if not state_name:
            continue

        normalized_state = normalize_name(state_name)

        if normalized_state not in wanted_states:
            continue

        raw_districts = (
            record.get("districts")
            or record.get("district")
            or []
        )

        district_names = []

        for district in raw_districts:

            if isinstance(district, str):
                district_name = district

            elif isinstance(district, dict):
                district_name = (
                    district.get("name")
                    or district.get("district")
                    or district.get("districtName")
                    or district.get("district_name")
                )

            else:
                district_name = None

            if district_name:
                district_names.append(str(district_name).strip())

        if district_names:
            directory[wanted_states[normalized_state]] = sorted(
                set(district_names),
                key=str.casefold
            )

    missing_states = [
        state for state in INDIAN_STATES
        if state not in directory
    ]

    if missing_states:
        raise ValueError(
            "District directory is missing: "
            + ", ".join(missing_states)
        )

    return directory


# ==================================================
# WEATHER LOCATION SEARCH
# ==================================================

STATE_ALIASES = {
    "andhrapradesh": ["andhra pradesh"],
    "arunachalpradesh": ["arunachal pradesh"],
    "chhattisgarh": ["chhattisgarh"],
    "madhyapradesh": ["madhya pradesh"],
    "tamilnadu": ["tamil nadu"],
    "uttarpradesh": ["uttar pradesh"],
    "uttarakhand": ["uttarakhand", "uttaranchal"],
    "westbengal": ["west bengal"],
    "telangana": ["telangana"],
    "odisha": ["odisha", "orissa"]
}


@st.cache_data(ttl=3600)
def search_indian_district(district, state):
    """
    Search the district name in India and accept only exact district
    and state matches. Never fall back to a result in another country.
    """
    params = {
        "name": district,
        "count": 100,
        "language": "en",
        "format": "json",
        "countryCode": "IN"
    }

    url = (
        "https://geocoding-api.open-meteo.com/v1/search?"
        + urlencode(params)
    )

    request = Request(
        url,
        headers={"User-Agent": "SmartCropRecommendation/1.0"}
    )

    with urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    results = data.get("results", [])

    requested_state = normalize_name(state)
    requested_district = normalize_name(district)

    allowed_aliases = STATE_ALIASES.get(
        requested_state,
        [state]
    )

    allowed_states = {
        normalize_name(alias)
        for alias in allowed_aliases
    }

    allowed_states.add(requested_state)

    verified_results = []

    for item in results:

        if item.get("country_code", "").upper() != "IN":
            continue

        result_name = normalize_name(item.get("name", ""))
        admin1 = normalize_name(item.get("admin1", ""))

        if result_name != requested_district:
            continue

        if admin1 not in allowed_states:
            continue

        verified_results.append(item)

    # Prefer a district-level result where Open-Meteo provides one.
    verified_results.sort(
        key=lambda item: (
            0 if str(item.get("feature_code", "")).startswith("ADM") else 1,
            -int(item.get("population") or 0)
        )
    )

    # FALLBACK FOR RAJANNA SIRCILLA
    # Sircilla is the official district headquarters.
    # Use its published headquarters coordinates if Open-Meteo
    # does not return an exact district match.

    if not verified_results and requested_state == "telangana":
        if requested_district in {"rajannasircilla", "sircilla"}:

            verified_results.append({
                "name": "Sircilla (Rajanna Sircilla district headquarters)",
                "latitude": 18.38,
                "longitude": 78.83,
                "country_code": "IN",
                "admin1": "Telangana",
                "feature_code": "PPLA"
            })

    return verified_results


# ==================================================
# WEATHER FORECAST API
# ==================================================

@st.cache_data(ttl=1800)
def get_weather(latitude, longitude):

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "precipitation,"
            "weather_code,"
            "wind_speed_10m"
        ),
        "daily": (
            "weather_code,"
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max,"
            "precipitation_sum,"
            "wind_speed_10m_max"
        ),
        "timezone": "auto",
        "forecast_days": 7
    }

    url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urlencode(params)
    )

    with urlopen(url, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def weather_description(code):

    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Freezing drizzle",
        57: "Heavy freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Thunderstorm with heavy hail"
    }

    return descriptions.get(
        int(code),
        "Weather information unavailable"
    )


# ==================================================
# DESIGN AND BACKGROUND
# ==================================================

st.markdown("""
<style>

.stApp {
    background: transparent !important;
}

video.farm-background {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    z-index: -2;
    filter: brightness(0.55);
}

.farm-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 20, 5, 0.55);
    z-index: -1;
    pointer-events: none;
}

h1, h2, h3, h4, p, label,
.stMarkdown, .stMarkdown p,
.stMarkdown li, .stMarkdown strong {
    color: white !important;
}

.hero {
    text-align: center;
    padding: 30px;
    margin-bottom: 25px;
    background: rgba(0, 0, 0, 0.75);
    border-radius: 20px;
}

.hero h1 {
    color: white !important;
    font-size: 36px;
}

.hero p {
    color: white !important;
}

div.stButton > button {
    background-color: #238636;
    color: white !important;
    border-radius: 9px;
    border: none;
    font-weight: 600;
    padding: 12px;
    width: 100%;
}

div.stButton > button p {
    color: white !important;
}

div.stButton > button:hover {
    background-color: #176b2b;
    color: white !important;
}

div[data-testid="stAlert"] {
    background-color: #000000 !important;
    border: 1px solid #777777 !important;
    border-radius: 10px;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] div,
div[data-testid="stAlert"] strong {
    color: #ffffff !important;
}

div[data-testid="stMetric"] {
    background-color: rgba(0, 0, 0, 0.85);
    padding: 15px;
    border-radius: 10px;
}

div[data-testid="stMetric"] label,
div[data-testid="stMetric"] div,
div[data-testid="stMetric"] p {
    color: white !important;
}

.stTextInput label,
.stNumberInput label,
.stSelectbox label,
.stFileUploader label {
    color: white !important;
}

.stTextInput input,
.stNumberInput input {
    color: black !important;
    background-color: white !important;
}

.stSelectbox div[data-baseweb="select"] {
    color: black !important;
}

.stCaption, .stCaption p {
    color: white !important;
}

</style>

<video class="farm-background" autoplay muted loop playsinline>
<source src="https://raw.githubusercontent.com/Varund5/Smart-Crop-Recommendation/main/crop.mp4" type="video/mp4">
</video>

<div class="farm-overlay"></div>
""", unsafe_allow_html=True)


# ==================================================
# SUPABASE CONNECTION
# ==================================================

try:

    supabase = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

except Exception:

    st.error("Supabase connection failed. Check Streamlit Secrets.")
    st.stop()


# ==================================================
# SESSION STATE
# ==================================================

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def open_page(page_name):
    st.session_state.page = page_name
    st.rerun()


def back_to_dashboard():
    open_page("Dashboard")


# ==================================================
# MAIN HEADING
# ==================================================

st.markdown("""
<div class="hero">
    <h1>🌱 Smart Crop Recommendation</h1>
    <p>Grow smarter. Choose better. Farm sustainably.</p>
    <p>INTELLIGENT AGRICULTURE</p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# LOGIN AND REGISTRATION
# ==================================================

if st.session_state.user is None:

    login_tab, signup_tab = st.tabs(["Login", "Register"])

    with login_tab:

        st.subheader("Welcome Back")

        email = st.text_input("Email", key="login_email")

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", key="login_button"):

            try:

                result = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })

                st.session_state.user = result.user
                st.session_state.page = "Dashboard"

                st.success("Login successful!")
                st.rerun()

            except Exception:
                st.error("Invalid email or password.")

    with signup_tab:

        st.subheader("Create Your Account")

        name = st.text_input("Full Name", key="signup_name")

        new_email = st.text_input(
            "Email Address",
            key="signup_email"
        )

        new_password = st.text_input(
            "Create Password",
            type="password",
            key="signup_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Create Account", key="signup_button"):

            if not name or not new_email or not new_password:
                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(new_password) < 8:
                st.error("Password must contain at least 8 characters.")

            else:

                try:

                    result = supabase.auth.sign_up({
                        "email": new_email,
                        "password": new_password,
                        "options": {
                            "data": {
                                "full_name": name
                            }
                        }
                    })

                    if result.session:

                        st.session_state.user = result.user
                        st.session_state.page = "Dashboard"

                        st.success("Account created successfully!")
                        st.rerun()

                    else:

                        st.success(
                            "Registration successful! "
                            "Verify your email and then log in."
                        )

                except Exception:
                    st.error("Registration failed. Check your details.")


# ==================================================
# APPLICATION AFTER LOGIN
# ==================================================

else:

    col1, col2 = st.columns([4, 1])

    with col1:
        st.success("You are logged in!")

    with col2:

        if st.button("Logout"):

            try:
                supabase.auth.sign_out()

            finally:
                st.session_state.user = None
                st.session_state.page = "Dashboard"
                st.rerun()


    # ==================================================
    # DASHBOARD
    # ==================================================

    if st.session_state.page == "Dashboard":

        st.title("Smart Agriculture Dashboard")
        st.write("Select a feature to continue.")

        features = [
            ("🌾 Crop Recommendation", "Crop Recommendation"),
            ("🧪 Soil Analysis", "Soil Analysis"),
            ("🌱 Fertilizer Guidance", "Fertilizer Guidance"),
            ("🌤️ Weather Insights", "Weather Insights"),
            ("🍃 Plant Disease Detection", "Plant Disease Detection"),
            ("📈 Crop Market Prices", "Crop Market Prices")
        ]

        for i in range(0, 6, 2):

            col1, col2 = st.columns(2)

            with col1:

                title, page = features[i]
                st.subheader(title)

                if st.button("Open " + page, key="feature_" + str(i)):
                    open_page(page)

            with col2:

                title, page = features[i + 1]
                st.subheader(title)

                if st.button("Open " + page, key="feature_" + str(i + 1)):
                    open_page(page)


    # ==================================================
    # CROP RECOMMENDATION
    # ==================================================

    elif st.session_state.page == "Crop Recommendation":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌾 Crop Recommendation")
        st.write("Enter your soil and climate information.")

        N = st.number_input("Nitrogen (N)", 0, 200, 90)
        P = st.number_input("Phosphorus (P)", 0, 200, 42)
        K = st.number_input("Potassium (K)", 0, 250, 43)

        temperature = st.number_input(
            "Temperature (°C)", 0.0, 60.0, 25.0
        )

        humidity = st.number_input(
            "Humidity (%)", 0.0, 100.0, 80.0
        )

        ph = st.number_input("Soil pH", 0.0, 14.0, 6.5)

        rainfall = st.number_input(
            "Rainfall (mm)", 0.0, 500.0, 200.0
        )

        if st.button("Recommend Crop"):

            try:

                model = joblib.load("crop_recommendation_model.pkl")

                input_data = pd.DataFrame([{
                    "N": N,
                    "P": P,
                    "K": K,
                    "temperature": temperature,
                    "humidity": humidity,
                    "ph": ph,
                    "rainfall": rainfall
                }])

                prediction = model.predict(input_data)

                st.success(
                    "Recommended Crop: " + prediction[0].upper()
                )

            except Exception as e:
                st.error("Prediction failed: " + str(e))


    # ==================================================
    # SOIL ANALYSIS
    # ==================================================

    elif st.session_state.page == "Soil Analysis":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🧪 Soil Analysis")
        st.write("Enter the values from your soil test report.")

        soil_n = st.number_input("Nitrogen (N)", 0, 200, 50)
        soil_p = st.number_input("Phosphorus (P)", 0, 200, 40)
        soil_k = st.number_input("Potassium (K)", 0, 250, 40)
        soil_ph = st.number_input("Soil pH", 0.0, 14.0, 6.5)

        if st.button("Analyze Soil"):

            st.subheader("Soil Test Summary")

            col1, col2, col3 = st.columns(3)

            col1.metric("Nitrogen", soil_n)
            col2.metric("Phosphorus", soil_p)
            col3.metric("Potassium", soil_k)

            st.metric("Soil pH", soil_ph)

            if soil_ph < 5.5:
                st.warning("Your soil is acidic.")

            elif soil_ph <= 7.5:
                st.success("Your soil pH is near neutral.")

            else:
                st.warning("Your soil is alkaline.")

            st.info(
                "NPK values are displayed as entered. Their status "
                "depends on the units and interpretation in your soil report."
            )


    # ==================================================
    # FERTILIZER GUIDANCE
    # ==================================================

    elif st.session_state.page == "Fertilizer Guidance":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌱 Fertilizer Guidance")

        st.write(
            "Get general fertilizer guidance based on "
            "your selected crop and soil test."
        )

        crop = st.selectbox(
            "Select Your Crop",
            [
                "Rice", "Wheat", "Maize", "Cotton",
                "Sugarcane", "Groundnut", "Tomato",
                "Potato", "Chickpea", "Other"
            ]
        )

        st.subheader("Soil Nutrient Status")

        nitrogen = st.selectbox(
            "Nitrogen (N)", ["Low", "Medium", "High"]
        )

        phosphorus = st.selectbox(
            "Phosphorus (P)", ["Low", "Medium", "High"]
        )

        potassium = st.selectbox(
            "Potassium (K)", ["Low", "Medium", "High"]
        )

        crop_needs = {
            "Rice": "Nitrogen management is important for rice.",
            "Wheat": "Balanced nitrogen and phosphorus support wheat growth.",
            "Maize": "Nitrogen is important for maize growth.",
            "Cotton": "Balanced nutrition supports cotton development.",
            "Sugarcane": "Nitrogen and potassium are important nutrients.",
            "Groundnut": "Phosphorus and calcium are important. Avoid excessive nitrogen.",
            "Tomato": "Balanced nutrition and potassium are important.",
            "Potato": "Potassium and balanced nitrogen are important.",
            "Chickpea": "Avoid excessive nitrogen; phosphorus is important.",
            "Other": "Use crop-specific guidance from your agricultural expert."
        }

        sources = {
            "Nitrogen": "Urea or another approved nitrogen fertilizer",
            "Phosphorus": "DAP or Single Super Phosphate (SSP)",
            "Potassium": "Muriate of Potash (MOP)"
        }

        if st.button("Generate Fertilizer Guidance"):

            st.subheader("Your Fertilizer Guidance")
            st.success("Selected crop: " + crop)
            st.info(crop_needs[crop])

            deficiencies = []

            if nitrogen == "Low":
                deficiencies.append(("Nitrogen", sources["Nitrogen"]))

            if phosphorus == "Low":
                deficiencies.append(("Phosphorus", sources["Phosphorus"]))

            if potassium == "Low":
                deficiencies.append(("Potassium", sources["Potassium"]))

            if deficiencies:

                st.warning("Nutrients marked low:")

                for nutrient, source in deficiencies:
                    st.write("**" + nutrient + ":** " + source)

            else:
                st.success("No low nutrient levels were selected.")

            st.subheader("Application Guidance")

            st.write("""
            - Follow the dose recommended by your soil-testing laboratory.
            - Apply fertilizer at the appropriate crop growth stages.
            - Split nitrogen applications where recommended.
            - Avoid excessive fertilizer application.
            - Consider soil pH, crop variety and local conditions.
            """)

            st.caption(
                "Educational guidance only. Exact fertilizer quantities "
                "require soil-test units, crop variety, location and growth stage."
            )


    # ==================================================
    # WEATHER INSIGHTS
    # ==================================================

    elif st.session_state.page == "Weather Insights":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌤️ Weather Insights")

        st.write(
            "Select any Indian state and district to check "
            "current weather and a 7-day forecast."
        )

        st.subheader("Select Your Location")

        selected_state = st.selectbox(
            "Select State",
            INDIAN_STATES,
            key="weather_state"
        )

        # Load all state/district names from one static JSON directory.
        try:

            with st.spinner("Loading Indian state and district directory..."):
                state_district_data = get_state_district_data()

            districts = state_district_data.get(selected_state, [])

            if not districts:

                st.error(
                    "No districts were found for " + selected_state + "."
                )
                st.stop()

            selected_district = st.selectbox(
                "Select District",
                districts,
                key="weather_district_" + normalize_name(selected_state)
            )

            st.caption(
                "State: "
                + selected_state
                + " | District: "
                + selected_district
            )

            if st.button("Get Weather", key="get_district_weather"):

                try:

                    with st.spinner("Verifying district location..."):

                        locations = search_indian_district(
                            selected_district,
                            selected_state
                        )

                    if not locations:

                        st.error(
                            "Weather location could not be verified "
                            "for "
                            + selected_district
                            + ", "
                            + selected_state
                            + ". Try again later or check the district name."
                        )

                    else:

                        selected_location = locations[0]

                        latitude = selected_location["latitude"]
                        longitude = selected_location["longitude"]

                        location_name = selected_location.get(
                            "name",
                            selected_district
                        )

                        st.success(
                            "Verified location: "
                            + location_name
                            + ", "
                            + selected_state
                            + ", India"
                        )

                        with st.spinner("Fetching weather forecast..."):

                            weather = get_weather(
                                latitude,
                                longitude
                            )

                        current = weather["current"]

                        st.subheader("Current Weather")

                        st.caption(
                            "Weather model update: "
                            + str(current["time"])
                        )

                        code = current["weather_code"]

                        st.markdown(
                            "### " + weather_description(code)
                        )

                        col1, col2, col3 = st.columns(3)

                        col1.metric(
                            "Temperature",
                            str(current["temperature_2m"]) + " °C"
                        )

                        col2.metric(
                            "Feels Like",
                            str(current["apparent_temperature"]) + " °C"
                        )

                        col3.metric(
                            "Humidity",
                            str(current["relative_humidity_2m"]) + " %"
                        )

                        col4, col5, col6 = st.columns(3)

                        col4.metric(
                            "Wind Speed",
                            str(current["wind_speed_10m"]) + " km/h"
                        )

                        col5.metric(
                            "Precipitation",
                            str(current["precipitation"]) + " mm"
                        )

                        col6.metric(
                            "Weather",
                            weather_description(code)
                        )

                        # 7 DAY FORECAST

                        st.subheader("7-Day Weather Forecast")

                        daily = weather["daily"]

                        forecast_df = pd.DataFrame({
                            "Date": daily["time"],
                            "Weather": [
                                weather_description(c)
                                for c in daily["weather_code"]
                            ],
                            "Max Temperature (°C)": daily[
                                "temperature_2m_max"
                            ],
                            "Min Temperature (°C)": daily[
                                "temperature_2m_min"
                            ],
                            "Rain Probability (%)": daily[
                                "precipitation_probability_max"
                            ],
                            "Rainfall (mm)": daily[
                                "precipitation_sum"
                            ],
                            "Max Wind (km/h)": daily[
                                "wind_speed_10m_max"
                            ]
                        })

                        st.dataframe(
                            forecast_df,
                            use_container_width=True,
                            hide_index=True
                        )

                        # FARMING INFORMATION

                        st.subheader("Farming Weather Information")

                        rain_today = daily["precipitation_sum"][0]
                        max_temp = daily["temperature_2m_max"][0]

                        if rain_today >= 5:

                            st.info(
                                "Rain is forecast for today. "
                                "Check field drainage and avoid "
                                "unnecessary irrigation."
                            )

                        else:

                            st.info(
                                "Significant rainfall is not forecast "
                                "for today. Check soil moisture "
                                "before irrigation."
                            )

                        if max_temp >= 35:

                            st.warning(
                                "High temperatures are forecast. "
                                "Monitor crop water stress."
                            )

                        else:

                            st.success(
                                "No high-temperature warning from "
                                "today's forecast threshold."
                            )

                        st.caption(
                            "District weather is an estimate based on "
                            "the forecast grid near the district location. "
                            "Actual local weather may vary. Data provided "
                            "by Open-Meteo."
                        )

                except Exception as e:

                    st.error(
                        "Unable to fetch weather data. "
                        "Check your internet connection and try again."
                    )

                    st.caption(str(e))

        except Exception as e:

            st.error(
                "Unable to load Indian state and district information."
            )

            st.caption(str(e))


    # ==================================================
    # PLANT DISEASE DETECTION
    # ==================================================

    elif st.session_state.page == "Plant Disease Detection":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🍃 Plant Disease Detection")

        st.write("Upload a clear image of a plant leaf.")

        uploaded_image = st.file_uploader(
            "Upload Leaf Image",
            type=["jpg", "jpeg", "png"]
        )

        if uploaded_image is not None:

            st.image(
                uploaded_image,
                caption="Uploaded Plant Image",
                use_container_width=True
            )

            st.info(
                "Image uploaded successfully. A trained image "
                "classification model must be connected before "
                "disease identification is available."
            )

        else:

            st.warning("Please upload a plant leaf image.")


    # ==================================================
    # CROP MARKET PRICES
    # ==================================================

    elif st.session_state.page == "Crop Market Prices":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("📈 Crop Market Prices")

        st.write(
            "Enter a crop and market to prepare a price record."
        )

        crop = st.selectbox(
            "Select Crop",
            [
                "Rice", "Wheat", "Maize", "Cotton",
                "Groundnut", "Tomato", "Potato",
                "Chickpea", "Sugarcane"
            ]
        )

        market = st.text_input("Enter Market Name")

        price = st.number_input(
            "Enter price per quintal (₹)",
            min_value=0.0,
            value=0.0
        )

        if st.button("Calculate Crop Value"):

            if not market:
                st.warning("Please enter a market name.")

            elif price <= 0:
                st.warning("Please enter a valid price.")

            else:

                st.success("Crop: " + crop)
                st.write("Market: " + market)

                st.metric(
                    "Entered Price",
                    f"₹{price:,.2f} / quintal"
                )

                st.info(
                    "This is a user-entered price, not a live market quote. "
                    "A live market data connection is required for current prices."
                )


    # ==================================================
    # INVALID PAGE
    # ==================================================

    else:

        st.error("Page not found.")

        if st.button("Return to Dashboard"):
            back_to_dashboard()
