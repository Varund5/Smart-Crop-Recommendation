
import streamlit as st
import pandas as pd
import joblib
from supabase import create_client

# Page configuration
st.set_page_config(
    page_title="Smart Crop Recommendation",
    page_icon="🌱",
    layout="centered"
)

# Background styling

st.markdown("""
<style>
.stApp {
    background:
    linear-gradient(rgba(0,40,0,0.65), rgba(0,40,0,0.65)),
    url("https://images.unsplash.com/photo-1500382017468-9049fed747ef");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}

h1, h2, h3, p, label {
    color: white;
}

div[data-testid="stAlert"] {
    background-color: #ffffff;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] div {
    color: #14532d !important;
}

div.stButton > button {
    background-color: #238636;
    color: white;
    border-radius: 8px;
    border: none;
}
</style>
""", unsafe_allow_html=True)


# Supabase connection
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

st.title("🌱 Smart Crop Recommendation")
st.write("Smart Farming for a Sustainable Future")

# Session state
if "user" not in st.session_state:
    st.session_state.user = None

# Login and registration
if st.session_state.user is None:

    login_tab, signup_tab = st.tabs(["Login", "Register"])

    with login_tab:
        st.subheader("Welcome Back")

        email = st.text_input("Email", key="login_email")
        password = st.text_input(
            "Password", type="password", key="login_password"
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

    with signup_tab:
        st.subheader("Create Your Account")

        name = st.text_input("Full Name", key="signup_name")
        new_email = st.text_input("Email Address", key="signup_email")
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
                            "data": {"full_name": name}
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

                except Exception as e:
                    st.error("Registration failed. Please check your details.")

# Crop recommendation page
else:
    st.success("You are logged in!")

    if st.button("Logout"):
        try:
            supabase.auth.sign_out()
        finally:
            st.session_state.user = None
            st.rerun()

    st.subheader("Enter Soil and Weather Details")

    N = st.number_input("Nitrogen (N)", 0, 200, 90)
    P = st.number_input("Phosphorus (P)", 0, 200, 42)
    K = st.number_input("Potassium (K)", 0, 250, 43)

    temperature = st.number_input("Temperature (°C)", 0.0, 60.0, 25.0)
    humidity = st.number_input("Humidity (%)", 0.0, 100.0, 80.0)
    ph = st.number_input("Soil pH", 0.0, 14.0, 6.5)
    rainfall = st.number_input("Rainfall (mm)", 0.0, 500.0, 200.0)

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
            st.success("Recommended Crop: " + prediction[0])

        except Exception:
            st.error("Prediction failed. Please try again.")
