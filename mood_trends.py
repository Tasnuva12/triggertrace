import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ================================================================
# MOOD TRENDS PAGE
# ================================================================

def show_mood_trends(conn):
    """Display mood trends and correlations"""
    
    st.title("📈 Mood Trends Over Time")
    st.write("Track your progress and identify patterns")
    
    cursor = conn.cursor()
    
    # ----------------------------------------------------------------
    # SECTION 1: TIME RANGE SELECTOR
    # ----------------------------------------------------------------
    col1, col2, col3 = st.columns(3)
    
    with col1:
        time_range = st.selectbox(
            "Time Period",
            ["Last 7 Days", "Last 30 Days", "Last 90 Days", "All Time"]
        )
    
    # Determine date filter
    if time_range == "Last 7 Days":
        days = 7
    elif time_range == "Last 30 Days":
        days = 30
    elif time_range == "Last 90 Days":
        days = 90
    else:
        days = 36500  # All time
    
    # ----------------------------------------------------------------
    # SECTION 2: MOOD LINE CHART
    # ----------------------------------------------------------------
    st.subheader("📊 Mood Over Time")
    
    cursor.execute(f"""
        SELECT 
            date,
            mood_rating,
            mood_7day_avg
        FROM MOOD_TRENDS
        WHERE date >= DATEADD(day, -{days}, CURRENT_DATE())
        ORDER BY date
    """)
    
    mood_data = cursor.fetchall()
    
    if mood_data:
        df_mood = pd.DataFrame(
            mood_data,
            columns=['Date', 'Mood', '7-Day Avg']
        )
        
        # Line chart with mood and moving average
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df_mood['Date'],
            y=df_mood['Mood'],
            mode='lines+markers',
            name='Daily Mood',
            line=dict(color='royalblue', width=2),
            marker=dict(size=6)
        ))
        
        fig.add_trace(go.Scatter(
            x=df_mood['Date'],
            y=df_mood['7-Day Avg'],
            mode='lines',
            name='7-Day Average',
            line=dict(color='orange', width=3, dash='dash')
        ))
        
        # Add threshold lines
        fig.add_hline(y=7, line_dash="dot", line_color="green",
                     annotation_text="Good Mood (7+)", annotation_position="right")
        fig.add_hline(y=4, line_dash="dot", line_color="red",
                     annotation_text="Low Mood (4-)", annotation_position="right")
        
        fig.update_layout(
            title='Your Mood Journey',
            xaxis_title='Date',
            yaxis_title='Mood Rating (1-10)',
            hovermode='x unified',
            height=500
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # ----------------------------------------------------------------
        # AI TREND ANALYSIS
        # ----------------------------------------------------------------
        st.write("---")
        st.subheader("🤖 AI Trend Analysis")
        
        with st.spinner("Analyzing your mood trends..."):
            trend_insight = get_mood_trend_ai_insight(
                conn,
                df_mood['Mood'].iloc[0],
                df_mood['Mood'].iloc[-1],
                df_mood['Mood'].mean(),
                days
            )
        
        st.info(f"💡 **AI Analysis:** {trend_insight}")
        
    else:
        st.info("No mood data for selected time range.")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 3: MOOD VOLATILITY ANALYSIS
    # ----------------------------------------------------------------
    st.subheader("📊 Mood Stability")
    
    if mood_data and len(df_mood) > 3:
        volatility = df_mood['Mood'].std()
        mood_range = df_mood['Mood'].max() - df_mood['Mood'].min()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric(
                "Mood Volatility",
                f"{volatility:.2f}",
                "Stable" if volatility < 1.5 else "Variable" if volatility < 2.5 else "Volatile"
            )
        
        with col2:
            st.metric(
                "Mood Range",
                f"{mood_range} points",
                f"From {df_mood['Mood'].min()} to {df_mood['Mood'].max()}"
            )
        
        if volatility < 1.5:
            st.success("✅ Your mood has been relatively stable during this period.")
        elif volatility < 2.5:
            st.info("📊 Your mood shows moderate variation—normal fluctuations.")
        else:
            st.warning("⚠️ Your mood has been quite variable. Consider tracking what causes the ups and downs.")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 4: BEST & WORST PERIODS
    # ----------------------------------------------------------------
    st.subheader("📅 Your Best & Worst Periods")
    
    if mood_data and len(df_mood) > 7:
        # Find best week
        df_mood['Week'] = pd.to_datetime(df_mood['Date']).dt.to_period('W')
        weekly_avg = df_mood.groupby('Week')['Mood'].mean().reset_index()
        
        best_week = weekly_avg.loc[weekly_avg['Mood'].idxmax()]
        worst_week = weekly_avg.loc[weekly_avg['Mood'].idxmin()]
        
        col_a, col_b = st.columns(2)
        
        with col_a:
            st.success(f"**🌟 Best Week**")
            st.metric("Week of", str(best_week['Week']), f"{best_week['Mood']:.1f}/10")
        
        with col_b:
            st.error(f"**😔 Challenging Week**")
            st.metric("Week of", str(worst_week['Week']), f"{worst_week['Mood']:.1f}/10")
        
        # AI insight on what made best week good
        with st.spinner("Understanding what worked..."):
            best_week_insight = get_best_period_ai_insight(conn, str(best_week['Week']))
        
        st.info(f"💡 **What helped during your best week:** {best_week_insight}")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 5: MOOD DISTRIBUTION
    # ----------------------------------------------------------------
    st.subheader("📊 Mood Distribution")
    
    if mood_data:
        fig_hist = px.histogram(
            df_mood,
            x='Mood',
            nbins=10,
            title='How Often You Experience Each Mood Level',
            color_discrete_sequence=['steelblue']
        )
        fig_hist.update_layout(
            xaxis_title='Mood Rating',
            yaxis_title='Number of Days',
            showlegend=False
        )
        
        st.plotly_chart(fig_hist, use_container_width=True)
        
        # Statistics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Average Mood", f"{df_mood['Mood'].mean():.1f}/10")
        
        with col2:
            st.metric("Highest Mood", f"{df_mood['Mood'].max()}/10")
        
        with col3:
            st.metric("Lowest Mood", f"{df_mood['Mood'].min()}/10")
        
        with col4:
            good_days = len(df_mood[df_mood['Mood'] >= 7])
            st.metric("Good Days", f"{good_days} days")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 6: MOOD IMPROVEMENT TIPS
    # ----------------------------------------------------------------
    st.subheader("💡 Personalized Insights")
    
    if mood_data:
        avg_mood = df_mood['Mood'].mean()
        recent_trend = df_mood['Mood'].iloc[-3:].mean() - df_mood['Mood'].iloc[:3].mean() if len(df_mood) >= 6 else 0
        
        if avg_mood >= 7:
            st.success("🎉 You're doing great! Your average mood is in the healthy range. Keep up whatever you're doing!")
        elif avg_mood >= 5:
            st.info("👍 Your mood is moderate. Look for patterns in your best days to understand what helps you feel better.")
        else:
            st.warning("💙 Your mood has been low. Consider reaching out to your support system or therapist for additional help.")
        
        if recent_trend > 1:
            st.success("📈 Positive trend: Your mood has been improving recently!")
        elif recent_trend < -1:
            st.warning("📉 Your mood has been declining. This might be a good time to review your coping strategies.")
    
    cursor.close()


# ================================================================
# AI FUNCTIONS
# ================================================================

def get_mood_trend_ai_insight(conn, first_mood, last_mood, avg_mood, days):
    """Generate AI analysis of mood trends"""
    
    try:
        cursor = conn.cursor()
        
        change = last_mood - first_mood
        direction = "improved" if change > 0 else "declined" if change < 0 else "remained stable"
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a supportive mental health assistant. Analyze this mood trend:
            Time period: Last {days} days
            Starting mood: {first_mood}/10
            Current mood: {last_mood}/10
            Average mood: {avg_mood:.1f}/10
            Overall trend: Mood has {direction}
            
            Provide 2-3 supportive sentences acknowledging their journey and offering encouragement or gentle suggestions.
            Be warm and hopeful.'
        ) as insight
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"Over the last {days} days, your mood has {direction}. Keep tracking to understand what helps you most."
            
    except Exception as e:
        return f"Your average mood is {avg_mood:.1f}/10. Continue monitoring your patterns."


def get_best_period_ai_insight(conn, week_period):
    """Analyze what made a good week good"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a supportive mental health assistant. 
            A person had their best mood during a particular week. 
            
            Suggest 2 things they should reflect on:
            - What activities or circumstances might have contributed to feeling better?
            - How can they recreate those positive conditions?
            
            Be encouraging and specific.'
        ) as insight
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return "Reflect on what was different during that week—activities, social connections, sleep patterns. Try to recreate those conditions."
            
    except Exception as e:
        return "Consider what was different during your best periods and try to recreate those conditions."