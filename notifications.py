import streamlit as st
from datetime import datetime, timedelta

# ================================================================
# NOTIFICATION SYSTEM
# ================================================================

def check_and_show_notifications(conn, user_id=1):
    """Check for and display relevant notifications - OPTIMIZED"""
    
    try:
        cursor = conn.cursor()
        
        # Single optimized query to get all status at once
        cursor.execute(f"""
            SELECT 
                MAX(date) as last_entry_date,
                DATEDIFF(day, MAX(date), CURRENT_DATE()) as days_inactive,
                AVG(CASE WHEN date >= DATEADD(day, -3, CURRENT_DATE()) 
                    THEN mood_rating END) as mood_3day,
                COUNT(CASE WHEN date >= DATEADD(day, -7, CURRENT_DATE()) 
                    AND medication_taken = FALSE THEN 1 END) as med_missed_week
            FROM JOURNAL_ENTRIES
            WHERE user_id = {user_id}
        """)
        
        status = cursor.fetchone()
        
        if not status or not status[0]:
            cursor.close()
            return  # No data yet
        
        days_inactive = status[1] if status[1] else 0
        mood_3day = status[2]
        med_missed = status[3] if status[3] else 0
        
        # Check for active crisis alerts
        cursor.execute(f"""
            SELECT message
            FROM ALERTS
            WHERE user_id = {user_id}
              AND alert_type = 'crisis'
              AND acknowledged = FALSE
              AND created_at >= DATEADD(day, -1, CURRENT_TIMESTAMP())
            LIMIT 1
        """)
        
        crisis_alert = cursor.fetchone()
        
        # Show notifications based on priority
        if crisis_alert:
            show_crisis_notification(crisis_alert[0])
        elif mood_3day and mood_3day < 4:
            show_wellness_checkin(conn, mood_3day)
        elif days_inactive >= 3:  # Changed from 2 to 3 to reduce frequency
            show_inactivity_reminder(conn, days_inactive)
        elif mood_3day and mood_3day >= 7:
            show_positive_reinforcement(conn, mood_3day)
        
        cursor.close()
        
    except Exception as e:
        # Silently fail if notifications can't load
        pass

# ================================================================
# NOTIFICATION TYPES
# ================================================================

def show_crisis_notification(message):
    """Display urgent crisis alert"""
    
    st.error("### 🚨 URGENT: We're Concerned About You")
    
    st.warning(f"""
    {message}
    
    ### 🆘 Immediate Help Available:
    
    **If you're in the US:**
    - 📞 Call **988** (Suicide & Crisis Lifeline)
    - 💬 Text **HOME** to **741741**
    
    **If you're in Bangladesh:**
    - 📞 Call **999** (Emergency)
    - 📞 Kaan Pete Roi: **01779554391**
    
    **International:**
    - 🌍 [befrienders.org](https://www.befrienders.org)
    
    ### You are not alone. Help is available. 💙
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("✅ I'm safe, thank you", use_container_width=True):
            st.success("We're glad you're safe. We're here whenever you need us. 💙")
    
    with col2:
        if st.button("🆘 Show me more resources", use_container_width=True):
            st.info("""
            **Additional Support:**
            - Contact your therapist
            - Call a trusted friend or family member
            - Visit your nearest emergency room
            - Stay with someone tonight
            """)


def show_wellness_checkin(conn, mood_3day):
    """Display supportive check-in for mood decline"""
    
    st.warning("### 💛 Check-In Time")
    
    # Generate AI message
    with st.spinner("Preparing personalized message..."):
        ai_message = get_wellness_checkin_ai_message(conn, mood_3day)
    
    st.write(ai_message)
    
    st.write("**How are you feeling right now?**")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("I'm okay, just a rough patch", use_container_width=True):
            st.success("That's understandable. Rough patches happen. We're here if you need us. 💙")
    
    with col2:
        if st.button("I could use some support", use_container_width=True):
            st.info("""
            **Support Resources:**
            - 📞 Call your therapist
            - 💬 Text a friend from your support list
            - 🧘 Try a coping strategy that's worked before
            - 📝 Journal about what's going on
            - 🆘 Crisis hotline: 988 (US) or 999 (BD)
            """)
    
    with col3:
        if st.button("Talk to someone now", use_container_width=True):
            st.error("""
            **Immediate Support:**
            - 📞 **988** (US Suicide & Crisis Lifeline)
            - 📞 **999** (Bangladesh Emergency)
            - 💬 **Text HOME to 741741**
            """)


def show_inactivity_reminder(conn, days_inactive):
    """Gentle reminder for inactive users"""
    
    st.info("### 👋 Hey There!")
    
    # Generate AI message
    with st.spinner("Creating personalized check-in..."):
        ai_message = get_inactivity_ai_message(conn, days_inactive)
    
    st.write(ai_message)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("I'm good, just busy 😊", use_container_width=True):
            st.success("Great to hear! Take your time. We're here when you're ready. 💙")
    
    with col2:
        if st.button("I've been struggling", use_container_width=True):
            st.write("Thanks for sharing. Would you like to make a quick journal entry about what's been going on?")
            if st.button("📝 Yes, let me journal"):
                st.info("Redirecting to journal entry...")


def show_positive_reinforcement(conn, mood_3day):
    """Celebrate good progress"""
    
    st.success("### 🎉 You're Doing Great!")
    
    # Generate AI encouragement
    with st.spinner("Preparing celebration..."):
        ai_message = get_positive_ai_message(conn, mood_3day)
    
    st.write(ai_message)
    
    st.balloons()


# ================================================================
# AI MESSAGE GENERATORS
# ================================================================

def get_wellness_checkin_ai_message(conn, mood_3day):
    """Generate caring check-in message using AI"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a caring mental health companion. A person''s mood has been low (average {mood_3day}/10) for the past 3 days.
            
            Write 2-3 caring, non-judgmental sentences checking in on them.
            Be warm, supportive, and remind them they''re not alone.
            Don''t be guilt-inducing or naggy.'
        ) as message
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"We noticed your mood has been lower than usual (around {mood_3day}/10) for the past few days. You don't have to go through this alone. We're here to support you. 💙"
            
    except Exception as e:
        return f"Your mood has been declining recently. Remember, it's okay to reach out for support. You're not alone in this. 💙"


def get_inactivity_ai_message(conn, days_inactive):
    """Generate friendly reminder message"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a friendly mental health companion. Someone hasn''t checked in for {days_inactive} days.
            
            Write 2 warm, friendly sentences checking in on them.
            Be casual, caring, and NOT guilt-inducing.
            Make them feel welcome, not pressured.'
        ) as message
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"We haven't heard from you in {days_inactive} days. Hope everything's okay! We're here whenever you're ready to check in. 💙"
            
    except Exception as e:
        return f"It's been {days_inactive} days since your last entry. No pressure—just checking in! 💙"


def get_positive_ai_message(conn, mood_3day):
    """Generate celebratory encouragement"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are an enthusiastic mental health cheerleader. Someone''s mood has been great (average {mood_3day}/10) for 3 days!
            
            Write 2 sentences celebrating their progress.
            Be genuinely happy for them and encouraging.
            Keep it warm and authentic, not cheesy.'
        ) as message
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"Your mood has been excellent lately (averaging {mood_3day}/10)! Whatever you're doing is working—keep it up! 🌟"
            
    except Exception as e:
        return f"You've been doing really well! Your mood has been great at {mood_3day}/10. Keep up the amazing work! 🌟"