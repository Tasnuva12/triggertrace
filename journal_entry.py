import streamlit as st
import pandas as pd
from datetime import datetime

# ================================================================
# JOURNAL ENTRY PAGE
# ================================================================

def show_journal_entry(conn):
    """Display the journal entry form"""
    
    st.title("📝 Daily Journal Entry")
    st.write("Take 2 minutes to check in with yourself.")
    
    # Create the form
    with st.form("journal_form"):
        st.subheader("How are you feeling today?")
        
        # Date picker
        entry_date = st.date_input(
            "Date",
            value=datetime.now(),
            help="Choose the date for this entry"
        )
        
        # Mood rating
        mood_rating = st.slider(
            "Rate your mood",
            min_value=1,
            max_value=10,
            value=5,
            help="1 = Very low, 10 = Excellent"
        )
        
        # Visual mood indicator
        if mood_rating >= 8:
            st.success(f"😊 Great mood! ({mood_rating}/10)")
        elif mood_rating >= 6:
            st.info(f"😐 Doing okay ({mood_rating}/10)")
        elif mood_rating >= 4:
            st.warning(f"😔 Struggling a bit ({mood_rating}/10)")
        else:
            st.error(f"😢 Very difficult day ({mood_rating}/10)")
        
        # Energy level
        energy_level = st.select_slider(
            "Energy Level",
            options=["Very Low", "Low", "Medium", "High", "Very High"],
            value="Medium"
        )
        
        # Sleep hours
        sleep_hours = st.number_input(
            "Hours of sleep last night",
            min_value=0.0,
            max_value=24.0,
            value=7.0,
            step=0.5,
            help="How many hours did you sleep?"
        )
        
        st.write("---")
        st.subheader("What triggered you today?")
        
        # Trigger category
        trigger_category = st.selectbox(
            "Trigger Category",
            options=[
                "None",
                "Family",
                "Work",
                "Social",
                "Sleep",
                "Health",
                "Money",
                "Other"
            ],
            help="What area of life was the trigger from?"
        )
        
        # Trigger event description
        trigger_event = st.text_area(
            "Describe what happened (optional)",
            placeholder="Example: Had an argument with family about my job...",
            help="What specifically triggered you?",
            height=100
        )
        
        # Physical symptoms
        st.subheader("Physical symptoms")
        physical_symptoms = st.multiselect(
            "Select any that apply",
            options=[
                "None",
                "Headache",
                "Fatigue",
                "Racing heart",
                "Tension",
                "Nausea",
                "Chest tightness",
                "Other"
            ]
        )
        physical_symptoms_str = ", ".join(physical_symptoms) if physical_symptoms else "None"
        
        st.write("---")
        st.subheader("Your thoughts and feelings")
        
        # Thoughts/feelings
        thoughts = st.text_area(
            "What thoughts are going through your mind?",
            placeholder="Example: I feel like I'm not good enough, they don't understand me...",
            help="Express your thoughts freely. This is private.",
            height=120
        )
        
        st.write("---")
        st.subheader("Coping & Self-Care")
        
        # Coping action
        coping_action = st.selectbox(
            "What did you do to cope?",
            options=[
                "None yet",
                "Took a walk",
                "Called a friend",
                "Listened to music",
                "Journaling",
                "Deep breathing",
                "Meditation",
                "Exercise",
                "Therapy session",
                "Took medication",
                "Watched TV/movies",
                "Stayed in bed",
                "Social media scrolling",
                "Other"
            ]
        )
        
        # Medication adherence
        medication_taken = st.checkbox(
            "✅ I took my medication today",
            value=True,
            help="Check this if you took your prescribed medication"
        )
        
        st.write("---")
        
        # Submit button
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col2:
            submit_button = st.form_submit_button(
                "💾 Save Entry",
                use_container_width=True
            )
        
        # Handle form submission
        if submit_button:
            # Crisis detection check
            crisis_keywords = [
                'suicide', 'kill myself', 'end it all', 
                'want to die', 'no point living', 'better off dead'
            ]
            
            thoughts_lower = thoughts.lower() if thoughts else ""
            crisis_detected = any(keyword in thoughts_lower for keyword in crisis_keywords)
            
            if crisis_detected:
                show_crisis_alert()
            else:
                # Save to database
                save_entry_to_database(
                    conn,
                    entry_date,
                    mood_rating,
                    energy_level,
                    sleep_hours,
                    trigger_event if trigger_event else "Normal day",
                    trigger_category,
                    physical_symptoms_str,
                    thoughts if thoughts else "No specific thoughts logged",
                    coping_action,
                    medication_taken
                )

# ================================================================
# CRISIS ALERT FUNCTION
# ================================================================

def show_crisis_alert():
    """Display urgent crisis resources"""
    st.error("### 🚨 URGENT: We're Here For You")
    
    st.warning("""
    Your recent entry shows you might be in crisis. **You are not alone.**
    
    ### 🆘 Immediate Help:
    
    **If you're in the US:**
    - 📞 Call **988** (Suicide & Crisis Lifeline)
    - 💬 Text **HOME** to **741741** (Crisis Text Line)
    
    **If you're in Bangladesh:**
    - 📞 Call **999** (National Emergency)
    - 📞 Kaan Pete Roi: **01779554391**
    
    **International:**
    - 🌍 Find your country: [befrienders.org](https://www.befrienders.org)
    
    ### Are you safe right now?
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("✅ I'm safe, false alarm", use_container_width=True):
            st.success("We're glad you're safe. We're here if you need us. 💙")
            st.info("Your entry has been saved. Consider reaching out to your therapist or a trusted person.")
    
    with col2:
        if st.button("🆘 I need help now", use_container_width=True):
            st.error("""
            **Please call one of the crisis numbers above immediately.**
            
            You can also:
            - Go to your nearest emergency room
            - Call a trusted friend or family member
            - Contact your therapist
            
            Your life matters. Help is available. 💙
            """)

# ================================================================
# DATABASE SAVE FUNCTION
# ================================================================

def save_entry_to_database(conn, date, mood, energy, sleep, trigger_event, 
                           trigger_cat, symptoms, thoughts, coping, medication):
    """Save journal entry to Snowflake"""
    
    try:
        cursor = conn.cursor()
        
        # Get the next entry_id
        cursor.execute("SELECT COALESCE(MAX(entry_id), 0) + 1 FROM JOURNAL_ENTRIES")
        next_id = cursor.fetchone()[0]
        
        # Insert the entry
        insert_query = """
        INSERT INTO JOURNAL_ENTRIES (
            entry_id, user_id, date, mood_rating, energy_level, sleep_hours,
            trigger_event, trigger_category, physical_symptoms, thoughts,
            coping_action, medication_taken
        ) VALUES (
            %s, 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        """
        
        cursor.execute(insert_query, (
            next_id,
            date,
            mood,
            energy,
            sleep,
            trigger_event,
            trigger_cat,
            symptoms,
            thoughts,
            coping,
            medication
        ))
        
        conn.commit()
        cursor.close()
        
        # Success message
        st.success("✅ Entry saved successfully!")
        st.balloons()
        
        st.info("""
        ### What's next?
        - Check the **📊 Dashboard** to see your summary
        - View **🔍 Patterns** to understand your triggers
        - Track your progress in **📈 Mood Trends**
        """)
        
    except Exception as e:
        st.error(f"❌ Error saving entry: {str(e)}")
        st.info("Please check your database connection and try again.")