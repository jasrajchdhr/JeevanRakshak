import streamlit as st

# --- Helper Functions ---

def analyze_risk(user_text):
    """
    Checks for keywords like 'suicide', 'kill myself', 'end it all'.
    If risk is detected, return 'HIGH_RISK'.
    Otherwise, return 'NORMAL'.
    """
    keywords = ['suicide', 'kill myself', 'end it all']
    # Normalize text for case-insensitive matching
    text_lower = user_text.lower()

    for keyword in keywords:
        if keyword in text_lower:
            return 'HIGH_RISK'

    return 'NORMAL'

def generate_response(user_text, risk_level):
    """
    Generates a response based on the risk level.
    """
    if risk_level == 'HIGH_RISK':
        return 'I hear you are in pain. Please hold on, I am alerting support.'
    else:
        return 'Tell me more about how you are feeling.'

# --- App Layout & Logic ---

def main():
    st.set_page_config(page_title="Mental Health Support Chatbot", page_icon="💚")

    st.title("💚 Mental Health Support Chatbot")

    # Sidebar: User Settings
    with st.sidebar:
        st.header("User Settings")
        st.text_input("Mock User ID", value="USER_12345")
        st.text_input("Emergency Contact Email", value="emergency@example.com")
        st.info("This is a prototype. In a real scenario, this data would be used to route help.")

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

        # Generate response
        response = generate_response(prompt, risk_level)

        # Add assistant response to chat history
        st.session_state.messages.append({"role": "assistant", "content": response})

        # Check for risk and set state
        if risk_level == 'HIGH_RISK':
            st.session_state.high_risk_detected = True
            st.rerun()

        # Display assistant response in chat message container
        with st.chat_message("assistant"):
            st.markdown(response)

if __name__ == "__main__":
    main()
