import streamlit as st
import requests
from flask import Response
import re
import json

BACKEND_URL = "http://localhost:5000"

def login():
    st.title("Login EQ chatbot")
    username = st.text_input("Username")
    password = st.text_input("Password", type='password') #type='password' masks the password input.
    if st.button("Login"):
        response = requests.post(f"{BACKEND_URL}/login", json={"username": username, "password": password})
        if response.status_code == 200:
            st.session_state['logged_in'] = True
            st.session_state['username'] = username
            st.session_state['role'] = response.json().get('role')
            st.success("Logged in successfully")
            st.rerun()
        else:
            st.error("Invalid credentials")

def logout():
    if st.button("Logout"):
        requests.post(f"{BACKEND_URL}/logout")
        st.session_state.clear()
        st.rerun()

def show_dashboard():
    st.title("EQ Dashboard")
    st.write(f"Welcome, {st.session_state['username']} (Role: {st.session_state['role']})")
    
    logout()
    
    # Fetch and display user data
    resp = requests.get(f"{BACKEND_URL}/userdata/{st.session_state['username']}")
    if resp.status_code == 200:
        user_data = resp.json()
        #st.json(user_data.get('holdings', {}))
        holdings = user_data.get('holdings', {})
        # Convert dict to list of dicts for table display
        holdings_list = [{"Stock": k, "Shares": v} for k, v in holdings.items()]
        st.subheader("Your Holdings")
        st.table(holdings_list)  # Displays in a clean table without braces

    else:
        st.error("Error loading user data")

    # PDF upload for super users
    if st.session_state['role'] == 'super':
        st.subheader("Upload PDF context")
        pdf_file = st.file_uploader("Choose PDF file", type=["pdf"])
        if pdf_file:
            files = {'pdf_file': (pdf_file.name, pdf_file.getvalue(), "application/pdf")}
            upload_resp = requests.post(f"{BACKEND_URL}/upload_pdf", files=files)
            if upload_resp.status_code == 200:
                st.success(upload_resp.json().get("message"))
            else:
                st.error(upload_resp.json().get("error"))

    # Chat interface for AI queries
    # Chat interface for AI queries
    st.subheader("Ask about your equities")
    query = st.text_input("Enter your question here")

    if st.button("Ask"):
        if not query.strip():
            st.warning("Please enter a question")
        else:
            payload = {"query": query}
            answer_resp = requests.post(f"{BACKEND_URL}/ask", json=payload)
            if answer_resp.status_code == 200:
                raw_text = answer_resp.text  # raw string from backend

                # Try parsing as JSON first
                try:
                    data = json.loads(raw_text)
                    answer = data["answer"]["parts"][0]["text"].strip()
                except Exception:
                    # Fallback to regex extraction if not valid JSON
                    match = re.search(r'"text":\s*"([^"]*?)"', raw_text, re.DOTALL)
                    if match:
                        answer = match.group(1).encode('utf-8').decode('unicode_escape').strip()
                    else:
                        answer = raw_text.strip()

                st.markdown("**AI Answer:**")
                st.write(answer)
            else:
                st.error(f"Failed to get answer from AI: {answer_resp.text}")
            # if answer_resp.status_code == 200:
                # answer = answer_resp.text  # read as plain text, not json
                # st.markdown("**AI Answer:**")
                # st.write(answer)
            # else:
                # st.error(f"Failed to get answer from AI: {answer_resp.text}")


def main():
    if 'logged_in' not in st.session_state or not st.session_state['logged_in']:
        login()
    else:
        show_dashboard()

if __name__ == "__main__":
    main()
