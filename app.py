
import streamlit as st
import pandas as pd
import joblib

# Load trained model
model = joblib.load("crop_recommendation_model.pkl")

# Website title
st.title("Smart Crop Recommendation System")
st.write("Enter soil and weather details to get a suitable crop recommendation.")

# Input fields
N = st.number_input("Nitrogen (N)", 0, 200, 90)
P = st.number_input("Phosphorus (P)", 0, 200, 42)
K = st.number_input("Potassium (K)", 0, 250, 43)

temperature = st.number_input("Temperature (°C)", 0.0, 60.0, 25.0)
humidity = st.number_input("Humidity (%)", 0.0, 100.0, 80.0)
ph = st.number_input("Soil pH", 0.0, 14.0, 6.5)
rainfall = st.number_input("Rainfall (mm)", 0.0, 500.0, 200.0)

# Prediction button
if st.button("Recommend Crop"):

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
