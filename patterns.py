import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ================================================================
# PATTERNS PAGE - TRIGGER ANALYSIS
# ================================================================

def show_patterns(conn):
    """Display trigger pattern analysis with AI insights"""
    
    st.title("🔍 Your Trigger Patterns")
    st.write("Understand what triggers you and when you're most vulnerable")
    
    cursor = conn.cursor()
    
    # ----------------------------------------------------------------
    # SECTION 1: TRIGGER FREQUENCY BAR CHART
    # ----------------------------------------------------------------
    st.subheader("📊 Trigger Frequency (Last 30 Days)")
    
    cursor.execute("""
        SELECT 
            trigger_category,
            frequency,
            avg_mood_after_trigger,
            avg_sleep_hours
        FROM TRIGGER_PATTERNS
        WHERE trigger_category != 'None'
        ORDER BY frequency DESC
    """)
    
    trigger_data = cursor.fetchall()
    
    if trigger_data:
        df_triggers = pd.DataFrame(
            trigger_data, 
            columns=['Trigger', 'Frequency', 'Avg Mood', 'Avg Sleep']
        )
        
        # Bar chart
        fig = px.bar(
            df_triggers, 
            x='Trigger', 
            y='Frequency',
            title='How Often Each Trigger Occurs',
            color='Frequency',
            color_continuous_scale='Reds',
            text='Frequency'
        )
        fig.update_traces(textposition='outside')
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Show the data table
        st.dataframe(df_triggers, use_container_width=True)
        
        # ----------------------------------------------------------------
        # AI INSIGHT FOR TOP TRIGGER
        # ----------------------------------------------------------------
        st.write("---")
        st.subheader("🤖 AI Analysis of Your Top Trigger")
        
        top_trigger = df_triggers.iloc[0]
        
        with st.spinner("Generating personalized insight..."):
            ai_insight = get_trigger_ai_insight(
                conn,
                top_trigger['Trigger'],
                top_trigger['Frequency'],
                top_trigger['Avg Mood']
            )
        
        st.info(f"💡 **AI Insight:** {ai_insight}")
        
    else:
        st.info("No trigger data yet. Keep logging to see patterns!")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 2: TRIGGER PIE CHART
    # ----------------------------------------------------------------
    st.subheader("📈 Trigger Distribution")
    
    if trigger_data:
        fig_pie = px.pie(
            df_triggers,
            values='Frequency',
            names='Trigger',
            title='What Triggers You Most?',
            color_discrete_sequence=px.colors.sequential.RdBu
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 3: DAY OF WEEK ANALYSIS
    # ----------------------------------------------------------------
    st.subheader("📅 When Do Triggers Happen?")
    
    cursor.execute("""
        SELECT 
            day_of_week,
            day_number,
            family_triggers,
            work_triggers,
            social_triggers,
            avg_mood
        FROM DAILY_SUMMARY
        ORDER BY day_number
    """)
    
    daily_data = cursor.fetchall()
    
    if daily_data:
        df_daily = pd.DataFrame(
            daily_data,
            columns=['Day', 'DayNum', 'Family', 'Work', 'Social', 'Avg Mood']
        )
        
        # Stacked bar chart for triggers by day
        fig_daily = go.Figure(data=[
            go.Bar(name='Family', x=df_daily['Day'], y=df_daily['Family'], marker_color='indianred'),
            go.Bar(name='Work', x=df_daily['Day'], y=df_daily['Work'], marker_color='lightsalmon'),
            go.Bar(name='Social', x=df_daily['Day'], y=df_daily['Social'], marker_color='lightblue')
        ])
        
        fig_daily.update_layout(
            barmode='stack',
            title='Triggers by Day of Week',
            xaxis_title='Day',
            yaxis_title='Number of Triggers',
            height=400
        )
        
        st.plotly_chart(fig_daily, use_container_width=True)
        
        # Find worst day
        df_daily['Total_Triggers'] = df_daily['Family'] + df_daily['Work'] + df_daily['Social']
        worst_day = df_daily.loc[df_daily['Total_Triggers'].idxmax()]
        
        st.warning(f"⚠️ **Pattern Detected:** {worst_day['Day']} is your most challenging day with {worst_day['Total_Triggers']} triggers on average.")
        
        # AI insight for day pattern
        with st.spinner("Analyzing weekly patterns..."):
            day_insight = get_day_pattern_ai_insight(
                conn,
                worst_day['Day'],
                worst_day['Total_Triggers']
            )
        
        st.info(f"💡 **AI Recommendation:** {day_insight}")
    
    st.write("---")
    
    # ----------------------------------------------------------------
    # SECTION 4: MOOD IMPACT BY TRIGGER
    # ----------------------------------------------------------------
    st.subheader("😔 How Triggers Affect Your Mood")
    
    if trigger_data:
        fig_impact = px.bar(
            df_triggers,
            x='Trigger',
            y='Avg Mood',
            title='Average Mood After Each Trigger Type',
            color='Avg Mood',
            color_continuous_scale='RdYlGn',
            range_color=[1, 10]
        )
        fig_impact.add_hline(y=7, line_dash="dash", line_color="green", 
                            annotation_text="Good mood threshold")
        fig_impact.add_hline(y=4, line_dash="dash", line_color="red",
                            annotation_text="Low mood threshold")
        
        st.plotly_chart(fig_impact, use_container_width=True)
    
    cursor.close()


# ================================================================
# AI FUNCTIONS
# ================================================================

def get_trigger_ai_insight(conn, trigger_category, frequency, avg_mood):
    """Generate AI insight about top trigger using Snowflake Cortex"""
    
    try:
        cursor = conn.cursor()
        
        # Use Cortex AI to generate insight
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a supportive mental health assistant. Analyze this pattern:
            Trigger type: {trigger_category}
            Frequency: {frequency} times in the last 30 days
            Average mood after: {avg_mood}/10
            
            Provide 2-3 caring, actionable sentences explaining this pattern and suggesting helpful strategies.
            Be warm, non-judgmental, and specific.'
        ) as insight
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"{trigger_category} triggers occur frequently ({frequency} times). Consider tracking what specifically happens during these events to identify patterns."
            
    except Exception as e:
        return f"{trigger_category} is your most common trigger. Understanding the specific circumstances around these events can help you prepare coping strategies."


def get_day_pattern_ai_insight(conn, worst_day, trigger_count):
    """Generate AI recommendation for day-of-week patterns"""
    
    try:
        cursor = conn.cursor()
        
        query = f"""
        SELECT SNOWFLAKE.CORTEX.COMPLETE(
            'claude-sonnet-4',
            'You are a supportive mental health assistant. A person experiences {trigger_count} triggers on average every {worst_day}.
            
            Provide 2 specific, actionable strategies they could use to prepare for or cope with {worst_day}s.
            Be practical and supportive.'
        ) as insight
        """
        
        cursor.execute(query)
        result = cursor.fetchone()
        cursor.close()
        
        if result and result[0]:
            return result[0]
        else:
            return f"Consider preparing self-care activities for {worst_day}s. Having a plan can help manage difficult days."
            
    except Exception as e:
        return f"Plan ahead for {worst_day}s with extra self-care and support."