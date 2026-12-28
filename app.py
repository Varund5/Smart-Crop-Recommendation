
import streamlit as st
import pandas as pd
import joblib
from supabase import create_client

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Smart Crop Recommendation",
    page_icon="🌱",
    layout="wide"
)

# --------------------------------------------------
# DESIGN AND BACKGROUND
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background: transparent !important;
}

/* Background video */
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

/* General text */
h1, h2, h3, h4, p, label,
.stMarkdown, .stMarkdown p,
.stMarkdown li, .stMarkdown strong {
    color: white !important;
}

/* Hero section */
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

/* Buttons */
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

/* Alert boxes: black background, white text */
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

/* Metric cards */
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

/* Input labels */
.stTextInput label,
.stNumberInput label,
.stSelectbox label,
.stFileUploader label {
    color: white !important;
}

/* Input fields */
.stTextInput input,
.stNumberInput input {
    color: black !important;
    background-color: white !important;
}

/* Select boxes */
.stSelectbox div[data-baseweb="select"] {
    color: black !important;
}

/* Dataframes */
.stDataFrame {
    background-color: white !important;
}

/* Captions */
.stCaption, .stCaption p {
    color: white !important;
}
</style>

<video class="farm-background" autoplay muted loop playsinline>
<source src="https://raw.githubusercontent.com/Varund5/Smart-Crop-Recommendation/main/crop.mp4" type="video/mp4">
</video>
<div class="farm-overlay"></div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SUPABASE CONNECTION
# --------------------------------------------------

try:
    supabase = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )
except Exception:
    st.error("Supabase connection failed. Check Streamlit Secrets.")
    st.stop()

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def open_page(page_name):
    st.session_state.page = page_name
    st.rerun()


def back_to_dashboard():
    open_page("Dashboard")


# --------------------------------------------------
# MAIN HEADING
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>🌱 Smart Crop Recommendation</h1>
    <p>Grow smarter. Choose better. Farm sustainably.</p>
    <p>INTELLIGENT AGRICULTURE</p>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# LOGIN AND REGISTRATION
# --------------------------------------------------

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

# --------------------------------------------------
# APPLICATION AFTER LOGIN
# --------------------------------------------------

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

    # ==============================================
    # DASHBOARD
    # ==============================================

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

    # ==============================================
    # CROP RECOMMENDATION
    # ==============================================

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

    # ==============================================
    # SOIL ANALYSIS
    # ==============================================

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
                "NPK values are displayed as entered. "
                "Their low, medium or high status depends on "
                "the units and interpretation in your soil report."
            )

    # ==============================================
    # FERTILIZER GUIDANCE
    # ==============================================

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
                deficiencies.append(
                    ("Nitrogen", sources["Nitrogen"])
                )

            if phosphorus == "Low":
                deficiencies.append(
                    ("Phosphorus", sources["Phosphorus"])
                )

            if potassium == "Low":
                deficiencies.append(
                    ("Potassium", sources["Potassium"])
                )

            if deficiencies:

                st.warning("Nutrients marked low:")

                for nutrient, source in deficiencies:
                    st.write(
                        "**" + nutrient + ":** " + source
                    )

            else:
                st.success(
                    "No low nutrient levels were selected."
                )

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
                "require soil-test units, crop variety, location and "
                "growth stage."
            )

    # ==============================================
    # WEATHER INSIGHTS
    # ==============================================

    elif st.session_state.page == "Weather Insights":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🌤️ Weather Insights")

        st.write(
            "This section will provide local weather information "
            "to support farming decisions."
        )

        location = st.text_input(
            "Enter your village or city"
        )

        st.info(
            "Live weather service integration is not yet connected. "
            "No live forecast is being displayed."
        )

        st.write("Weather information useful for farming:")

        st.write("""
        - Temperature
        - Rainfall forecast
        - Humidity
        - Wind conditions
        - Irrigation planning
        """)

    # ==============================================
    # PLANT DISEASE DETECTION
    # ==============================================

    elif st.session_state.page == "Plant Disease Detection":

        if st.button("← Back to Dashboard"):
            back_to_dashboard()

        st.title("🍃 Plant Disease Detection")

        st.write(
            "Upload a clear image of a plant leaf."
        )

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
                "Image uploaded successfully. An image classification "
                "model must be connected before this application can "
                "identify diseases."
            )

        else:
            st.warning("Please upload a plant leaf image.")

    # ==============================================
    # CROP MARKET PRICES
    # ==============================================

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

    # ==============================================
    # INVALID PAGE
    # ==============================================

    else:

        st.error("Page not found.")

        if st.button("Return to Dashboard"):
            back_to_dashboard()
