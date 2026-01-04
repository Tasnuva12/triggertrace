import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# ================================================================
# DASHBOARD PAGE
# ================================================================

def show_dashboard(conn):
    """Display the main dashboard with wellness summary"""
    
    st.title("📊 Your Wellness Dashboard")
    st.write("Overview of your mental health patterns")
    
    # Get data from database
    cursor = conn.cursor()
    
    # ----------------------------------------------------------------
    # SECTION 1: KEY METRICS (Top of page)
    # ----------------------------------------------------------------
    st.subheader("📈 This Month Summary")
    
    # Query for current month stats
    cursor.execute("""
        SELECT 
            COUNT(*) as entry_count,
            ROUND(AVG(mood_rating), 1) as avg_mood,
            ROUND(AVG(sleep_hours), 1) as avg_sleep,
            SUM(CASE WHEN medication_taken = FALSE THEN 1 ELSE 0 END) as medication_missed
        FROM JOURNAL_ENTRIES
        WHERE date >= DATE_TRUNC('month', CURRENT_DATE())
    """)
    
    stats = cursor.fetchone()
    
    # Display metrics in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📝 Journal Entries",
            value=stats[0] if stats[0] else 0,
            delta=f"{stats[0]} this month" if stats[0] else "Start journaling!"
        )
    
    with col2:
        avg_mood = stats[1] if stats[1] else 0
        mood_emoji = "😊" if avg_mood >= 7 else "😐" if avg_mood >= 5 else "😔"
        st.metric(
            label=f"{mood_emoji} Average Mood",
            value=f"{avg_mood}/10" if avg_mood else "N/A",
            delta="Good" if avg_mood >= 7 else "Needs attention" if avg_mood < 5 else "Stable"
        )
    
    with col3:
        avg_sleep = stats[2] if stats[2] else 0
        st.metric(
            label="😴 Avg Sleep",
            value=f"{avg_sleep} hrs" if avg_sleep else "N/A",
            delta="Healthy" if avg_sleep >= 7 else "Low" if avg_sleep < 6 else "OK"
        )
    
    with col4:
        med_missed = stats[3] if stats[3] else 0
        st.metric(
            label="💊 Medication",
            value=f"{med_missed} missed" if med_missed else "✅ All taken",
            delta="Good!" if med_missed == 0 else "Reminder needed"
        )
    
    st.write("---")
    st.write("---")
    
    # ----------------------------------------------------------------
    # AI MONTHLY SUMMARY (ADD THIS NEW SECTION)
    # ----------------------------------------------------------------
    st.subheader("🤖 AI Monthly Summary")
    
    # Get top trigger
    cursor.execute("""
        SELECT trigger_category
        FROM TRIGGER_PATTERNS
        WHERE trigger_category != 'None'
        ORDER BY frequency DESC
        LIMIT 1
    """)
    
    top_trigger_result = cursor.fetchone()
    top_trigger = top_trigger_result[0] if top_trigger_result else "various factors"
    
    # Generate AI summary
    with st.spinner("Analyzing your month..."):
        ai_summary = get_dashboard_summary_ai(
            conn,
            stats[1] if stats[1] else 0,
            stats[0] if stats[0] else 0,
            top_trigger
        )
    
    st.info(f"💡 **Your Month at a Glance:** {ai_summary}")
    
    st.write("---")
    
    # (Rest of dashboard continues with SECTION 2: ACTIVE ALERTS...)
    
    # ----------------------------------------------------------------
    # SECTION 2: ACTIVE ALERTS
    # ----------------------------------------------------------------
    st.subheader("🚨 Active Alerts")
    
    cursor.execute("""
        SELECT alert_type, priority, message, created_at
        FROM ALERTS
        WHERE user_id = 1 
          AND acknowledged = FALSE
        ORDER BY 
            CASE priority
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'MEDIUM' THEN 3
                ELSE 4
            END,
            created_at DESC
        LIMIT 5
    """)
    
    alerts = cursor.fetchall()
    
    if alerts:
        for alert in alerts:
            alert_type, priority, message, created = alert
            
            if priority == 'CRITICAL':
                st.error(f"🚨 **URGENT**: {message}")
            elif priority == 'HIGH':
                st.warning(f"⚠️ **Warning**: {message}")
            else:
                st.info(f"💡 **Notice**: {message}")
    else:
        st.success("✅ No active alerts - you're doing well!")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 3: RECENT MOOD TREND
    # ----------------------------------------------------------------
    st.subheader("📈 Mood Trend (Last 7 Days)")
    
    cursor.execute("""
        SELECT date, mood_rating
        FROM JOURNAL_ENTRIES
        WHERE date >= DATEADD(day, -7, CURRENT_DATE())
        ORDER BY date
    """)
    
    mood_data = cursor.fetchall()
    
    if mood_data:
        df_mood = pd.DataFrame(mood_data, columns=['Date', 'Mood'])
        
        # Simple text-based trend
        if len(df_mood) >= 2:
            recent_avg = df_mood['Mood'].tail(3).mean()
            older_avg = df_mood['Mood'].head(3).mean() if len(df_mood) >= 6 else df_mood['Mood'].iloc[0]
            
            if recent_avg > older_avg + 1:
                st.success("📈 **Improving!** Your mood has been trending upward.")
            elif recent_avg < older_avg - 1:
                st.warning("📉 **Declining** Your mood has been dropping. Consider reaching out for support.")
            else:
                st.info("➡️ **Stable** Your mood has been relatively consistent.")
        
        # Show the data
        st.dataframe(
            df_mood.set_index('Date'),
            use_container_width=True
        )
    else:
        st.info("Start logging entries to see your mood trend!")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 4: TOP TRIGGERS
    # ----------------------------------------------------------------
    st.subheader("🎯 Your Top Triggers (Last 30 Days)")
    
    cursor.execute("""
        SELECT trigger_category, frequency, avg_mood_after_trigger
        FROM TRIGGER_PATTERNS
        WHERE trigger_category != 'None'
        ORDER BY frequency DESC
        LIMIT 5
    """)
    
    triggers = cursor.fetchall()
    
    if triggers:
        for trigger in triggers:
            category, count, avg_mood = trigger
            
            # Create a visual bar
            col_a, col_b = st.columns([3, 1])
            
            with col_a:
                st.write(f"**{category}** - {count} times")
                # Simple progress bar visual
                bar_length = int((count / triggers[0][1]) * 20)  # Relative to max
                st.progress(count / triggers[0][1])
            
            with col_b:
                st.write(f"Avg mood: {avg_mood}/10")
    else:
        st.info("No trigger data yet. Keep logging!")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 5: WHAT HELPS YOU
    # ----------------------------------------------------------------
    st.subheader("🛠️ What's Been Helping")
    
    cursor.execute("""
        SELECT coping_action, times_used, avg_mood_when_used
        FROM COPING_EFFECTIVENESS
        WHERE coping_action != 'None yet'
        ORDER BY avg_mood_when_used DESC
        LIMIT 5
    """)
    
    coping = cursor.fetchall()
    
    if coping:
        st.write("**Your most effective coping strategies:**")
        
        for strategy in coping:
            action, times, avg_mood = strategy
            
            effectiveness = "🌟" if avg_mood >= 7 else "👍" if avg_mood >= 6 else "👌"
            st.write(f"{effectiveness} **{action}** - Used {times} times (avg mood: {avg_mood}/10)")
    else:
        st.info("Keep tracking coping strategies to see what works best!")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    

# ================================================================
# HELPER FUNCTIONS
# ================================================================

def get_mood_emoji(mood_rating):
    """Return emoji based on mood rating"""
    if mood_rating >= 8:
        return "😊"
    elif mood_rating >= 6:
        return "😐"
    elif mood_rating >= 4:
        return "😔"
    else:
        return "😢"
    


def get_dashboard_summary_ai(conn, avg_mood, entry_count, top_trigger):
    """Generate AI summary of overall wellness"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a supportive mental health assistant reviewing someone''s monthly summary:
            - They logged {entry_count} entries this month
            - Average mood: {avg_mood}/10
            - Most common trigger: {top_trigger}
            
            Write 2-3 sentences summarizing their month and offering one specific, actionable insight.
            Be supportive and constructive.'
        ) as summary
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"This month you logged {entry_count} entries with an average mood of {avg_mood}/10. Keep tracking to discover more patterns!"
            
    except Exception as e:
        return f"You've been actively tracking your mental health. Keep it up!"
        return f"You've been actively tracking your mental health. Keep it up!"