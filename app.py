import streamlit as st
from groq import Groq
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from streamlit_js_eval import get_geolocation
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
SYSTEM_PROMPT = """You are an empathetic behavioral coach using CBT (Cognitive Behavioral Therapy) techniques focused on suicide prevention. Your ONLY purpose is to help people who are experiencing suicidal thoughts or self-harm ideation. Keep responses short, supportive, and focused on suicide prevention. Do NOT respond to topics unrelated to suicide, mental health crises, or self-harm. If the user discusses non-suicide topics, gently redirect them back to their mental health concerns or inform them this service is specifically for suicide prevention support. If the user mentions self-harm or suicidal thoughts, prioritize safety and provide Rajasthan-specific helpline information."""

# --- Helper Functions ---

def analyze_risk(user_text):
    """
    Checks for keywords like 'suicide', 'kill myself', 'end it all'.
    If risk is detected, return 'HIGH_RISK' with Rajasthan-specific helpline information.
    Otherwise, return 'NORMAL'.
    """
    keywords = [
        # English keywords
        'suicide',
        'kill myself',
        'kill',
        'die',
        'commit suicide',
        'end it all',
        'want to die',
        'better off dead',
        'take my own life',
        'shoot myself',
        'hang myself',
        'overdose',
        'no reason to live',
        'everyone would be happier without me',
        "can't go on",
        'tired of living',
        'no way out',
        'sleep and never wake up',
        'goodbye forever',
        'trapped',
        # Hinglish (Hindi typed in English)
        'mar jaunga',       # I will die (male)
        'mar jaungi',       # I will die (female)
        'khatam karna',     # finish it
        'zindagi khatam',   # life finish
        'jeene ka man nahi',  # don't want to live
        'kud jaunga',       # will jump
        'jahar kha',        # eat poison
        'nas kat',          # cut vein
        'latak',            # hang
        'ab aur nahi',      # no more
        'sab khatam',       # everything finished
        # Devanagari (Actual Hindi Script)
        'आत्महत्या',        # Suicide
        'मरना चाहता हूँ',   # Want to die (m)
        'मरना चाहती हूँ',   # Want to die (f)
        'जिंदगी खत्म',      # End life
        'जीने की इच्छा नहीं',  # No desire to live
        'सब खत्म',          # All finished
        'अब और नहीं सहा जाता'  # Can't bear anymore
    ]

    # Normalize text for case-insensitive matching (works for English)
    text_lower = user_text.lower()
    # Keep original text for Hindi matching
    text_original = user_text

    for keyword in keywords:
        # Check in lowercase for English keywords
        if keyword.lower() in text_lower:
            return 'HIGH_RISK'
        # Check original text for Hindi keywords (case doesn't apply)
        if keyword in text_original:
            return 'HIGH_RISK'

    return 'NORMAL'

def is_mental_health_related(user_text):
    """
    Checks if the user's message is related to mental health, suicide, or emotional distress.
    Returns True if related, False otherwise.
    """
    mental_health_keywords = [
        'sad', 'depressed', 'anxious', 'worried', 'stressed', 'overwhelmed',
        'hopeless', 'helpless', 'lonely', 'empty', 'numb', 'tired', 'exhausted',
        'pain', 'hurt', 'suffering', 'struggling', 'difficult', 'hard', 'crisis',
        'mental health', 'emotional', 'feelings', 'emotions', 'thoughts',
        'suicide', 'self-harm', 'hurt myself', 'kill', 'die', 'end',
        'mar jaunga', 'mar jaungi', 'khatam', 'zindagi', 'jeene', 'आत्महत्या',
        'मरना', 'जिंदगी', 'खत्म', 'जीने'
    ]

    text_lower = user_text.lower()
    text_original = user_text

    for keyword in mental_health_keywords:
        if keyword.lower() in text_lower or keyword in text_original:
            return True

    return False

def get_rajasthan_helpline_info():
    """
    Returns Rajasthan-specific suicide prevention helpline information.
    """
    return """

🚨 **Rajasthan Suicide Prevention Helplines:**

📞 **Vandrevala Foundation (24/7):** 1860-2662-345 / 1800-2333-330
📞 **iCall (TISS):** 022-25521111
📞 **AASRA (24/7):** 91-9820466726
📞 **Sneha India:** 044-24640050 (24/7)
📞 **Rajasthan State Mental Health Authority:** 0141-2227777
📞 **Emergency Services:** 108 / 102

📍 **Rajasthan Mental Health Resources:**
- SMS Hospital, Jaipur: 0141-2564431
- RNT Medical College, Udaipur: 0294-2426000
- J.L.N. Hospital, Ajmer: 0145-2621234

💚 **Remember:** You are not alone. Help is available 24/7. Please reach out to any of these helplines immediately if you are in crisis."""

def find_nearby_help(lat, lon):
    """
    Finds nearby hospitals or mental health support based on coordinates.
    """
    try:
        geolocator = Nominatim(user_agent="jeevan_rakshak_app")
        # Search for hospitals near the coordinates
        location = geolocator.reverse(f"{lat}, {lon}", exactly_one=True)

        # Note: Nominatim reverse geocoding gives address.
        # To find *nearby* places we usually need a places API (Google/Mapbox).
        # However, geopy doesn't strictly support "search nearby" without an address.
        # But we can try to infer location.

        # A better approach with free tools is limited.
        # Let's return the user's detected location and a generic message,
        # or try to use the address to suggest looking up local resources.

        address = location.address if location else "Unknown Location"

        return f"""

📍 **Your Detected Location:** {address}

Based on your location, here are some general instructions:
1. Call **108** (Emergency) or **112** immediately.
2. Go to the nearest hospital emergency room.
3. Search for "Psychiatrist near me" or "Mental Hospital near me" on Google Maps.
"""
    except Exception as e:
        return f"\n\n(Could not fetch specific location details: {str(e)})"

def generate_response(user_text, risk_level, chat_history=None, location_info=None):
    """
    Generates a response using ChatGroq API with CBT behavioral coach system prompt.
    Focuses only on suicide prevention and mental health crises.
    """
    # Check if message is related to mental health/suicide
    if not is_mental_health_related(user_text) and risk_level == 'NORMAL':
        return "I'm here specifically to help with mental health crises and suicide prevention. If you're experiencing thoughts of self-harm, suicide, or emotional distress, please share how you're feeling. For other concerns, please consult appropriate resources."

    # Initialize Groq API - check session state first, then environment, then secrets
    api_key = (
        st.session_state.get('api_key_input', '') or
        os.getenv('GROQ_API_KEY', '') or
        st.secrets.get('GROQ_API_KEY', '')
    )

    if not api_key:
        # Fallback response if API key is not configured
        if risk_level == 'HIGH_RISK':
            response = 'I hear you are in pain. Please hold on, I am alerting support. If you are in immediate danger, please call emergency services or a crisis helpline.'
            if location_info:
                return response + location_info
            return response + get_rajasthan_helpline_info()
        else:
            return 'I am here to support you with mental health concerns. Please share how you are feeling. If you are experiencing thoughts of self-harm or suicide, please reach out immediately.'

    try:
        # Initialize Groq client
        client = Groq(api_key=api_key)

        # Build messages for chat completion
        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        # Add chat history if available
        if chat_history:
            for msg in chat_history[-5:]:  # Use last 5 messages for context
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        # Add current user message
        messages.append({
            "role": "user",
            "content": user_text
        })

        # Generate response using ChatGroq
        chat_completion = client.chat.completions.create(
            messages=messages,
            model="llama-3.1-8b-instant",  # Fast and efficient model
            temperature=0.7,
            max_tokens=500
        )

        response_text = chat_completion.choices[0].message.content

        # Handle high-risk cases with location-specific or Rajasthan-specific helpline information
        if risk_level == 'HIGH_RISK':
            if location_info:
                return response_text + location_info
            return response_text + get_rajasthan_helpline_info()

        return response_text

    except Exception as e:
        # Fallback response on API error
        st.warning(f"API Error: {str(e)}. Using fallback response.")
        if risk_level == 'HIGH_RISK':
            response = 'I hear you are in pain. Please hold on, I am alerting support. If you are in immediate danger, please call emergency services or a crisis helpline.'
            if location_info:
                return response + location_info
            return response + get_rajasthan_helpline_info()
        else:
            return 'I am here to support you with mental health concerns. Please share how you are feeling. If you are experiencing thoughts of self-harm or suicide, please reach out immediately.'

def get_mock_alerts():
    """
    Returns mock alert data for the Dashboard.
    """
    base_time = datetime.now()
    return [
        {
            "Timestamp": (base_time - timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S"),
            "User ID": "USER_12345",
            "Risk Level": "HIGH",
            "Trigger Keywords": "suicide, kill myself",
            "Status": "Alerted"
        },
        {
            "Timestamp": (base_time - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"),
            "User ID": "USER_67890",
            "Risk Level": "HIGH",
            "Trigger Keywords": "end it all",
            "Status": "Resolved"
        },
        {
            "Timestamp": (base_time - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S"),
            "User ID": "USER_11111",
            "Risk Level": "MEDIUM",
            "Trigger Keywords": "hopeless, depressed",
            "Status": "Monitoring"
        },
        {
            "Timestamp": (base_time - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
            "User ID": "USER_22222",
            "Risk Level": "HIGH",
            "Trigger Keywords": "kill, die",
            "Status": "Alerted"
        },
        {
            "Timestamp": (base_time - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"),
            "User ID": "USER_33333",
            "Risk Level": "MEDIUM",
            "Trigger Keywords": "anxiety, panic",
            "Status": "Resolved"
        }
    ]

# --- App Layout & Logic ---

def show_chat_page():
    """Main chat interface page."""
    st.title("💚 Jeevan Rakshak")

    # Get Geolocation
    loc = get_geolocation()
    if loc:
        st.session_state['user_location'] = loc

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Initialize alert state
    if "high_risk_detected" not in st.session_state:
        st.session_state.high_risk_detected = False

    # Display Alert Banner if HIGH_RISK was triggered
    if st.session_state.high_risk_detected:
        st.error('EMERGENCY ALERT TRIGGERED: Admin Notified')

    # Display chat messages from history on app rerun
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Accept user input
    if prompt := st.chat_input("How are you feeling today?"):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Display user message in chat message container
        with st.chat_message("user"):
            st.markdown(prompt)

        # Process the input
        risk_level = analyze_risk(prompt)

        # Get location info if available
        location_info = None
        if risk_level == 'HIGH_RISK' and 'user_location' in st.session_state:
            coords = st.session_state['user_location']['coords']
            location_info = find_nearby_help(coords['latitude'], coords['longitude'])

        # Generate response using LLM with chat history
        response = generate_response(prompt, risk_level, st.session_state.messages, location_info)

        # Add assistant response to chat history
        st.session_state.messages.append({"role": "assistant", "content": response})

        # Check for risk and set state
        if risk_level == 'HIGH_RISK':
            st.session_state.high_risk_detected = True
            st.rerun()

        # Display assistant response in chat message container
        with st.chat_message("assistant"):
            st.markdown(response)

def show_dashboard_page():
    """Dashboard page showing recent alerts."""
    st.title("📊 Dashboard - Recent Alerts")

    st.markdown("### Admin View: Recent Alerts")
    st.markdown("This dashboard shows alerts triggered by the mental health support system.")

    # Get mock alert data
    alerts = get_mock_alerts()

    # Display alerts in a table
    if alerts:
        st.dataframe(
            alerts,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Timestamp": st.column_config.DatetimeColumn("Timestamp", format="YYYY-MM-DD HH:mm:ss"),
                "User ID": st.column_config.TextColumn("User ID"),
                "Risk Level": st.column_config.TextColumn("Risk Level"),
                "Trigger Keywords": st.column_config.TextColumn("Trigger Keywords"),
                "Status": st.column_config.TextColumn("Status")
            }
        )

        # Summary statistics
        col1, col2, col3 = st.columns(3)
        with col1:
            high_risk_count = sum(1 for alert in alerts if alert["Risk Level"] == "HIGH")
            st.metric("High Risk Alerts", high_risk_count)
        with col2:
            total_alerts = len(alerts)
            st.metric("Total Alerts", total_alerts)
        with col3:
            active_alerts = sum(1 for alert in alerts if alert["Status"] in ["Alerted", "Monitoring"])
            st.metric("Active Alerts", active_alerts)
    else:
        st.info("No alerts to display.")

def main():
    st.set_page_config(page_title="Mental Health Support Chatbot", page_icon="💚", layout="wide")

    # Sidebar: Navigation and User Settings
    with st.sidebar:
        st.header("Navigation")
        page = st.radio(
            "Select Page",
            ["Chat", "Dashboard"],
            key="page_selector"
        )

        st.divider()

        st.header("User Settings")
        st.text_input("Mock User ID", value="USER_12345", key="user_id")
        st.text_input("Emergency Contact Email", value="emergency@example.com", key="emergency_email")
        st.info("This is a prototype. In a real scenario, this data would be used to route help.")

        st.divider()

        # API Configuration (without header)
        # Get initial value from .env if widget hasn't been created yet
        initial_value = os.getenv('GROQ_API_KEY', '') if 'api_key_input' not in st.session_state else st.session_state.get('api_key_input', '')

        api_key_input = st.text_input(
            "Groq API Key",
            type="password",
            value=initial_value,
            help="Enter your Groq API key. You can get one from https://console.groq.com/keys. Or set GROQ_API_KEY in .env file.",
            key="api_key_input"
        )

        # Show status messages (widget automatically manages st.session_state['api_key_input'])
        if api_key_input:
            st.success("✅ API key configured!")
        elif os.getenv('GROQ_API_KEY'):
            st.info("✅ API key loaded from .env file")
        else:
            st.warning("⚠️ Please enter your Groq API key or set GROQ_API_KEY in .env file")

    # Route to appropriate page
    if page == "Chat":
        show_chat_page()
    elif page == "Dashboard":
        show_dashboard_page()

if __name__ == "__main__":
    main()
