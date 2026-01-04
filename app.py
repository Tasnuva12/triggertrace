import streamlit as st
import snowflake.connector
import pandas as pd
from journal_entry import show_journal_entry  # ADD THIS LINE
import streamlit as st
import snowflake.connector
import pandas as pd
from dashboard import show_dashboard
from patterns import show_patterns
from mood_trends import show_mood_trends
from notifications import check_and_show_notifications


# ================================================================
# PAGE CONFIGURATION
# ================================================================
st.set_page_config(
    page_title="TriggerTrace - Mental Health Tracker",
    page_icon="🧠",
    layout="wide"
)

# ================================================================
# SNOWFLAKE CONNECTION
# ================================================================
@st.cache_resource
def get_snowflake_connection():
    """Connect to Snowflake database"""
    return snowflake.connector.connect(
        user='TM12',          # Replace with your Snowflake username
        password='ThisIsALongPass2025',       # Replace with your Snowflake password
        account='YFRDOSQ-WQ86298',         # Replace with your account identifier
        warehouse='COMPUTE_WH',
        database='TRIGGERTRACE_DB',
        schema='PUBLIC'
    )

# ================================================================
# MAIN APP
# ================================================================
def main():
    # Title and welcome message
    st.title("🧠 TriggerTrace")
    st.subheader("Personal Mental Health Pattern Tracker")
    
    # Get connection ONCE (cached)
    conn = get_snowflake_connection()
    
    # CHECK FOR NOTIFICATIONS FIRST
    with st.spinner("Checking your status..."):
        check_and_show_notifications(conn)
    
    st.write("---")
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Go to:",
        ["🏠 Home", "📝 Journal Entry", "📊 Dashboard", "🔍 Patterns", "📈 Mood Trends"]
    )
    
    # Show different content based on selection
    if page == "🏠 Home":
        show_home(conn)  # CHANGED: Pass conn
    elif page == "📝 Journal Entry":
        show_journal_entry(conn)
    elif page == "📊 Dashboard":
        show_dashboard(conn)
    elif page == "🔍 Patterns":
        show_patterns(conn)
    elif page == "📈 Mood Trends":
        show_mood_trends(conn)
# ================================================================
# HOME PAGE
# ================================================================
def show_home(conn):
    """Home page with AI-powered welcome"""
    
    st.write("## Welcome to TriggerTrace! 💙")
    
    st.markdown("""
    TriggerTrace helps you understand your mental health patterns through data-driven insights.
    
    ### What you can do:
    - 📝 **Journal Entry**: Log your daily mood, triggers, and thoughts
    - 📊 **Dashboard**: See your wellness summary at a glance
    - 🔍 **Pattern Analysis**: Discover what triggers you most
    - 📈 **Mood Trends**: Track your progress over time
    
    ### Getting Started:
    Click **"📝 Journal Entry"** in the sidebar to make your first entry!
    """)
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # AI-POWERED PERSONALIZED GREETING
    # ----------------------------------------------------------------
    st.write("### 💬 Personal Check-In")
    
    try:
        cursor = conn.cursor()
        
        # Get user's recent status
        cursor.execute("""
            SELECT 
                MAX(date) as last_entry,
                COUNT(*) as total_entries,
                ROUND(AVG(mood_rating), 1) as recent_mood
            FROM JOURNAL_ENTRIES
            WHERE date >= DATEADD(day, -7, CURRENT_DATE())
        """)
        
        status = cursor.fetchone()
        last_entry = status[0]
        total_entries = status[1] if status[1] else 0
        recent_mood = status[2] if status[2] else None
        
        # Generate AI personalized greeting
        if total_entries > 0 and recent_mood:
            with st.spinner("Preparing your personalized message..."):
                greeting = get_personalized_greeting_ai(conn, total_entries, recent_mood)
            
            st.info(f"💡 {greeting}")
        else:
            st.info("👋 Welcome! Start your journey by making your first journal entry.")
        
        cursor.close()
        
    except Exception as e:
        st.info("👋 Welcome back! Ready to check in today?")
    
    st.write("---")
    
    # Database connection test
    st.write("### 🔌 System Status")
    
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as entry_count FROM JOURNAL_ENTRIES")
        result = cursor.fetchone()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.success("✅ Connected to Snowflake")
        
        with col2:
            st.metric("Total Journal Entries", result[0])
        
        cursor.close()
        
    except Exception as e:
        st.error(f"❌ Connection issue: {str(e)}")


def get_personalized_greeting_ai(conn, total_entries, recent_mood):
    """Generate AI personalized greeting"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a warm, supportive mental health companion. 
            A user has logged {total_entries} entries in the past week.
            Their recent average mood is {recent_mood}/10.
            
            Write 1-2 friendly sentences greeting them and acknowledging their journey.
            Be warm, encouraging, and personal. Keep it under 40 words.'
        ) as greeting
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"Great to see you! You've been consistent with {total_entries} entries this week. Keep up the amazing work!"
            
    except Exception as e:
        return f"Welcome back! You've logged {total_entries} entries recently. That's wonderful progress!"
# ================================================================
# RUN THE APP
# ================================================================
if __name__ == "__main__":
    main()