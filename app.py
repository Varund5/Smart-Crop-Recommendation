
import streamlit as st
import pandas as pd
import joblib
from supabase import create_client

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="SmartFarm",
    page_icon="🌱",
    layout="wide"
)

# ---------------- DESIGN ----------------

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
    background: rgba(0, 25, 5, 0.48);
    z-index: -1;
    pointer-events: none;
}

.hero {
    text-align: center;
    padding: 30px 20px;
    margin: 15px 0 30px;
    background: rgba(0, 30, 10, 0.65);
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 18px;
}

.hero h1 {
    color: white;
    font-size: 36px;
}

.hero p {
    color: #e0eee0;
    font-size: 16px;
}

h1, h2, h3, label {
    color: white !important;
}

p, li {
    color: white;
}

div[data-baseweb="input"] input {
    background-color: white;
    color: #173b20;
}

div.stButton > button {
    background-color: #238636;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: 600;
    padding: 12px;
    width: 100%;
}

div.stButton > button:hover {
    background-color: #176b2b;
    color: white;
}

.feature-card {
    background: rgba(0, 35, 12, 0.78);
    padding: 20px;
    border-radius: 14px;
    border: 1px solid rgba(255,255,255,0.2);
    min-height: 190px;
}

.feature-card h3 {
    color: #b9edb9 !important;
}

.feature-card p {
    color: white;
    font-size: 14px;
}

div[data-testid="stAlert"] {
    background-color: white;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] div {
    color: #14532d !important;
}

</style>

<video class="farm-background" autoplay muted loop playsinline>
    <source src="https://raw.githubusercontent.com/Varund5/Smart-Crop-Recommendation/main/crop.mp4" type="video/mp4">
</video>

<div class="farm-overlay"></div>
""", unsafe_allow_html=True)


# ---------------- SUPABASE CONNECTION ----------------

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)


# ---------------- SESSION STATE ----------------

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def open_page(page_name):
    st.session_state.page = page_name
    st.rerun()


def back_to_dashboard():
    open_page("Dashboard")


# ---------------- LOGIN AND REGISTRATION ----------------

if st.session_state.user is None:

    st.markdown("""
    <div class="hero">
        <h1>🌱 Smart Crop Recommendation</h1>
        <p>Grow smarter. Choose better. Farm sustainably.</p>
    </div>
    """, unsafe_allow_html=True)

    login_tab, signup_tab = st.tabs(["Login", "Register"])

    with login_tab:

        st.subheader("Welcome Back")

        email = st.text_input("Email", key="login_email")

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login"):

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

        if st.button("Create Account"):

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


# ---------------- LOGGED-IN APPLICATION ----------------

else:

    # TOP HEADER

    st.markdown("""
    <div class="hero">
        <h1>🌱 SmartFarm</h1>
        <p>Technology-driven tools designed to support smarter agriculture.</p>
    </div>
    """, unsafe_allow_html=True)

    header_col1, header_col2 = st.columns([4, 1])

    with header_col1:
        st.write("Welcome to your Smart Farming Dashboard")

    with header_col2:
        if st.button("Logout"):
            try:
                supabase.auth.sign_out()
            finally:
                st.session_state.user = None
                st.session_state.page = "Dashboard"
                st.rerun()

    # ---------------- DASHBOARD ----------------

    if st.session_state.page == "Dashboard":

        st.subheader("Your Farming Dashboard")

        st.write(
            "Select a tool below to explore its features."
        )

        # FIRST ROW

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("""
            <div class="feature-card">
                <h3>🌾 Crop Recommendation</h3>
                <p>Get suitable crop recommendations using soil nutrients and climate conditions.</p>
                <p><b>AVAILABLE NOW</b></p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Open Crop Recommendation", key="crop_btn"):
                open_page("Crop Recommendation")

        with col2:
            st.markdown("""
            <div class="feature-card">
                <h3>🌱 Soil Analysis</h3>
                <p>Understand nitrogen, phosphorus, potassium and soil pH values.</p>
                <p><b>AVAILABLE NOW</b></p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Open Soil Analysis", key="soil_btn"):
                open_page("Soil Analysis")

        with col3:
            st.markdown("""
            <div class="feature-card">
                <h3>🧪 Fertilizer Guidance</h3>
                <p>Explore fertilizer guidance based on soil nutrient requirements.</p>
                <p><b>IN DEVELOPMENT</b></p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Open Fertilizer Guidance", key="fert_btn"):
                open_page("Fertilizer Guidance")

        st.write("")

        # SECOND ROW

        col4, col5, col6 = st.columns(3)

        with col4:
            st.markdown("""
            <div class="feature-card">
                <h3>🌦️ Weather Insights</h3>
                <p>Explore weather information to support agricultural planning.</p>
                <p><b>IN DEVELOPMENT</b></p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Open Weather Insights", key="weather_btn"):
                open_page("Weather Insights")

        with col5:
            st.markdown("""
            <div class="feature-card">
                <h3>🍃 Plant Disease Detection</h3>
                <p>Identify possible plant diseases using leaf images.</p>
                <p><b>IN DEVELOPMENT</b></p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Open Disease Detection", key="disease_btn"):
                open_page("Plant Disease Detection")

        with col6:
            st.markdown("""
            <div class="feature-card">
                <h3>📈 Crop Market Prices</h3>
                <p>Explore crop market price information.</p>
                <p><b>IN DEVELOPMENT</b></p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Open Market Prices", key="market_btn"):
                open_page("Crop Market Prices")


    # ---------------- CROP RECOMMENDATION PAGE ----------------

    elif st.session_state.page == "Crop Recommendation":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌾 Crop Recommendation")

        st.write(
            "Enter your soil and weather details "
            "to find a suitable crop."
        )

        N = st.number_input("Nitrogen (N)", 0, 200, 90)

        P = st.number_input("Phosphorus (P)", 0, 200, 42)

        K = st.number_input("Potassium (K)", 0, 250, 43)

        temperature = st.number_input(
            "Temperature (°C)", 0.0, 60.0, 25.0
        )

        humidity = st.number_input(
            "Humidity (%)", 0.0, 100.0, 80.0
        )

        ph = st.number_input(
            "Soil pH", 0.0, 14.0, 6.5
        )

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
                st.error("Prediction failed.")
                st.error(str(e))


    # ---------------- SOIL ANALYSIS PAGE ----------------

    elif st.session_state.page == "Soil Analysis":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌱 Soil Analysis")

        st.write(
            "Enter your soil test values to understand "
            "your soil's nutrient levels and pH."
        )

        N = st.number_input(
            "Nitrogen (N)", 0, 200, 90, key="soil_n"
        )

        P = st.number_input(
            "Phosphorus (P)", 0, 200, 42, key="soil_p"
        )

        K = st.number_input(
            "Potassium (K)", 0, 250, 43, key="soil_k"
        )

        ph = st.number_input(
            "Soil pH", 0.0, 14.0, 6.5, key="soil_ph"
        )

        if st.button("Analyse My Soil"):

            st.subheader("Your Soil Report")

            c1, c2, c3 = st.columns(3)

            c1.metric("Nitrogen", N)
            c2.metric("Phosphorus", P)
            c3.metric("Potassium", K)

            st.markdown("### Nutrient Information")

            st.write(
                "**Nitrogen:** Supports leaf growth "
                "and plant development."
            )

            st.write(
                "**Phosphorus:** Supports root development, "
                "flowering and fruit formation."
            )

            st.write(
                "**Potassium:** Helps regulate water and "
                "supports overall plant health."
            )

            st.markdown("### Soil pH Result")

            st.metric("Soil pH", ph)

            if ph < 5.5:
                st.warning(
                    "Your soil is acidic. Nutrient availability "
                    "may be affected."
                )

            elif ph <= 7.5:
                st.success(
                    "Your soil pH is near neutral, a range "
                    "suitable for many crops."
                )

            else:
                st.warning(
                    "Your soil is alkaline. Some nutrients "
                    "may be less available to plants."
                )

            st.info(
                "NPK interpretation depends on laboratory units "
                "and local soil standards. Consult a soil test "
                "report for precise fertility recommendations."
            )


    # ---------------- FERTILIZER GUIDANCE PAGE ----------------

    
elif st.session_state.page == "Fertilizer Guidance":

    if st.button("← Back to Dashboard"):
        back_to_dashboard()

    st.title("Fertilizer Guidance")
    st.write(
        "Get crop-specific fertilizer guidance "
        "using your soil test results."
    )

    crop = st.selectbox(
        "Select Your Crop",
        [
            "Rice", "Wheat", "Maize", "Cotton",
            "Sugarcane", "Groundnut", "Tomato",
            "Potato", "Chickpea", "Other"
        ]
    )

    st.subheader("Soil Test Results")

    st.caption(
        "Select the nutrient status shown in your soil "
        "test report. Do not guess these values."
    )

    nitrogen = st.selectbox(
        "Nitrogen (N)",
        ["Low", "Medium", "High"]
    )

    phosphorus = st.selectbox(
        "Phosphorus (P)",
        ["Low", "Medium", "High"]
    )

    potassium = st.selectbox(
        "Potassium (K)",
        ["Low", "Medium", "High"]
    )

    crop_needs = {
        "Rice": "Nitrogen management is especially important.",
        "Wheat": "Nitrogen and phosphorus support crop growth.",
        "Maize": "Nitrogen management is important for growth.",
        "Cotton": "Balanced nutrition supports plant and boll development.",
        "Sugarcane": "Nitrogen and potassium are important nutrients.",
        "Groundnut": "Phosphorus and calcium are important; avoid excessive nitrogen.",
        "Tomato": "Balanced nutrition and potassium are important.",
        "Potato": "Potassium and balanced nitrogen are important.",
        "Chickpea": "Avoid excessive nitrogen; phosphorus is important.",
        "Other": "Use crop-specific recommendations from your local agricultural office."
    }

    fertilizer_sources = {
        "Nitrogen": "Urea or other approved nitrogen fertilizers",
        "Phosphorus": "DAP or Single Super Phosphate (SSP)",
        "Potassium": "Muriate of Potash (MOP)"
    }

    if st.button("Generate Fertilizer Guidance"):

        st.subheader("Your Fertilizer Guidance")

        st.success(f"Selected crop: {crop}")

        st.info(crop_needs[crop])

        deficiencies = []

        if nitrogen == "Low":
            deficiencies.append(
                ("Nitrogen", fertilizer_sources["Nitrogen"])
            )

        if phosphorus == "Low":
            deficiencies.append(
                ("Phosphorus", fertilizer_sources["Phosphorus"])
            )

        if potassium == "Low":
            deficiencies.append(
                ("Potassium", fertilizer_sources["Potassium"])
            )

        if deficiencies:

            st.warning("Nutrients marked low in your soil report:")

            for nutrient, source in deficiencies:
                st.write(f"**{nutrient}:** {source}")

        else:
            st.success(
                "No low nutrient levels were selected. "
                "Maintain balanced soil nutrition."
            )

        st.subheader("Application Guidance")

        st.write("""
        - Follow the fertilizer dose recommended by your
          soil-testing laboratory.
        - Apply fertilizers at the crop-appropriate growth stages.
        - Split nitrogen applications where recommended.
        - Avoid excessive fertilizer application.
        - Consider soil pH, irrigation and local crop conditions.
        """)

        st.caption(
            "Educational guidance only. Exact fertilizer "
            "quantities and application schedules require "
            "soil-test units, crop variety, location and growth stage."
        )



    # ---------------- WEATHER INSIGHTS PAGE ----------------

    elif st.session_state.page == "Weather Insights":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌦️ Weather Insights")

        st.write(
            "Weather information can help farmers plan "
            "irrigation, sowing and harvesting."
        )

        location = st.text_input(
            "Enter your village, town or city",
            placeholder="Example: Hyderabad"
        )

        if st.button("Check Weather"):

            if location.strip():
                st.info(
                    f"Selected location: {location}"
                )

                st.warning(
                    "Live weather data integration is "
                    "under development."
                )
            else:
                st.warning("Please enter a location.")


    # ---------------- PLANT DISEASE DETECTION PAGE ----------------

    elif st.session_state.page == "Plant Disease Detection":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🍃 Plant Disease Detection")

        st.write(
            "Upload a clear image of a plant leaf "
            "to prepare it for disease detection."
        )

        uploaded_file = st.file_uploader(
            "Upload Leaf Image",
            type=["jpg", "jpeg", "png"]
        )

        if uploaded_file is not None:

            st.image(
                uploaded_file,
                caption="Uploaded Leaf Image",
                use_container_width=True
            )

            st.warning(
                "The disease detection model is still "
                "under development. No diagnosis is "
                "being generated yet."
            )


    # ---------------- CROP MARKET PRICES PAGE ----------------

    elif st.session_state.page == "Crop Market Prices":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("📈 Crop Market Prices")

        st.write(
            "Explore agricultural market prices "
            "for different crops."
        )

        crop = st.selectbox(
            "Select Crop",
            [
                "Rice", "Wheat", "Maize", "Cotton",
                "Groundnut", "Sugarcane", "Tomato",
                "Onion", "Potato", "Chilli"
            ]
        )

        location = st.text_input(
            "Enter Market Location",
            placeholder="Example: Hyderabad"
        )

        if st.button("View Market Prices"):

            if location.strip():
                st.info(
                    f"Selected crop: {crop}"
                )

                st.info(
                    f"Selected market: {location}"
                )

                st.warning(
                    "Live market price integration is "
                    "under development."
                )

            else:
                st.warning("Please enter a market location.")
