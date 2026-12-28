
import streamlit as st
import pandas as pd
import joblib
from supabase import create_client

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Smart Crop Recommendation",
    page_icon="🌱",
    layout="centered"
)

# ---------------- BACKGROUND AND DESIGN ----------------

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
    filter: brightness(0.60);
}

.farm-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 25, 5, 0.35);
    z-index: -1;
    pointer-events: none;
}

.hero {
    text-align: center;
    padding: 35px 20px 25px;
    margin: 20px 0 30px;
    background: rgba(0, 30, 10, 0.55);
    border: 1px solid rgba(255,255,255,0.25);
    border-radius: 20px;
    backdrop-filter: blur(10px);
}

.hero-icon {
    font-size: 42px;
    margin-bottom: 8px;
}

.hero-tag {
    color: #c5e8c5;
    font-size: 11px;
    letter-spacing: 4px;
    font-weight: 600;
}

.hero h1 {
    color: white;
    font-size: 36px;
    font-weight: 700;
    margin: 12px 0;
}

.hero p {
    color: #e0eee0;
    font-size: 16px;
}

.hero-line {
    width: 65px;
    height: 3px;
    background: #8bd48b;
    margin: 22px auto 0;
    border-radius: 5px;
}

h2, h3, label {
    color: white !important;
}

div[data-baseweb="input"] input {
    background-color: rgba(255,255,255,0.95);
    color: #173b20;
}

div[data-baseweb="input"] {
    border-radius: 8px;
}

div.stButton > button {
    background-color: #238636;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: 600;
    padding: 10px 20px;
    width: 100%;
}

div.stButton > button:hover {
    background-color: #176b2b;
    color: white;
}

button[data-baseweb="tab"] {
    color: white;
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


# ---------------- MAIN HEADING ----------------

st.markdown("""
<div class="hero">
    <div class="hero-icon">🌱</div>
    <div class="hero-tag">INTELLIGENT AGRICULTURE</div>
    <h1>Smart Crop Recommendation</h1>
    <p>Grow smarter. Choose better. Farm sustainably.</p>
    <div class="hero-line"></div>
</div>
""", unsafe_allow_html=True)


# ---------------- SESSION STATE ----------------

if "user" not in st.session_state:
    st.session_state.user = None


# ---------------- LOGIN AND REGISTRATION ----------------

if st.session_state.user is None:

    login_tab, signup_tab = st.tabs(["Login", "Register"])

    # LOGIN

    with login_tab:

        st.subheader("Welcome Back")

        email = st.text_input(
            "Email",
            key="login_email"
        )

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

                st.success("Login successful!")
                st.rerun()

            except Exception:
                st.error("Invalid email or password. Please try again.")

    # REGISTER

    with signup_tab:

        st.subheader("Create Your Account")

        name = st.text_input(
            "Full Name",
            key="signup_name"
        )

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
                        st.success("Account created successfully!")
                        st.rerun()

                    else:

                        st.success(
                            "Registration successful! "
                            "Please verify your email, then log in."
                        )

                except Exception:
                    st.error("Registration failed. Please check your details.")


# ---------------- LOGGED-IN APPLICATION ----------------

else:

    st.success("You are logged in!")

    if st.button("Logout"):

        try:
            supabase.auth.sign_out()

        finally:
            st.session_state.user = None
            st.rerun()

    # ---------------- CROP RECOMMENDATION ----------------

    st.subheader("🌾 Crop Recommendation")

    st.write("Enter your soil and weather details.")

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

            st.error("Prediction failed. Please try again.")
            st.error(str(e))

    # ---------------- SOIL ANALYSIS ----------------

    st.divider()

    st.subheader("🌱 Soil Analysis")

    st.write(
        "Understand your soil nutrient values "
        "and soil pH."
    )

    if st.button("Analyse My Soil"):

        st.markdown("### Soil Nutrient Report")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Nitrogen (N)", N)

        with col2:
            st.metric("Phosphorus (P)", P)

        with col3:
            st.metric("Potassium (K)", K)

        st.markdown("### Nutrient Information")

        st.write(
            f"**Nitrogen: {N}** – Supports leaf growth "
            "and healthy plant development."
        )

        st.write(
            f"**Phosphorus: {P}** – Supports root "
            "development, flowering and fruit formation."
        )

        st.write(
            f"**Potassium: {K}** – Helps plants regulate "
            "water and maintain overall health."
        )

        st.markdown("### Soil pH Analysis")

        st.metric("Your Soil pH", ph)

        if ph < 5.5:

            st.warning(
                "Your soil is acidic. Some crops may have "
                "difficulty absorbing nutrients."
            )

        elif ph <= 7.5:

            st.success(
                "Your soil pH is near neutral, a range "
                "suitable for many crops."
            )

        else:

            st.warning(
                "Your soil is alkaline. Nutrient availability "
                "may be affected for some crops."
            )

        st.info(
            "Note: NPK interpretation depends on soil-test "
            "units, local soil standards and crop requirements. "
            "Use a laboratory soil test for precise fertility advice."
        )

