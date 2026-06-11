# components/dashboard.py

import streamlit as st
import pandas as pd
import plotly.express as px


def show_dashboard(result):

    st.markdown("## 📊 Interview Performance Dashboard")

    # ==========================
    # SCORE UTAMA
    # ==========================

    score = result.get("overall_score", 0)

    col1, col2 = st.columns([1, 1])

    with col1:
        st.metric(
            label="Overall Score",
            value=f"{score}/100"
        )

    with col2:
        if score >= 85:
            st.success("🌟 Excellent")
        elif score >= 70:
            st.info("👍 Good")
        elif score >= 55:
            st.warning("⚡ Average")
        else:
            st.error("❌ Needs Improvement")

    st.progress(score / 100)

    st.divider()

    # ==========================
    # SCORE BREAKDOWN
    # ==========================

    st.subheader("📈 Score Breakdown")

    criteria = result.get("criteria_scores", {})

    if criteria:

        df = pd.DataFrame({
            "Criteria": list(criteria.keys()),
            "Score": list(criteria.values())
        })

        fig = px.bar(
            df,
            x="Criteria",
            y="Score",
            text="Score",
            title="Evaluation Criteria Scores"
        )

        fig.update_layout(
            yaxis_range=[0, 100]
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()

    # ==========================
    # KELEBIHAN
    # ==========================

    st.subheader("💪 Strengths")

    strengths = result.get("strengths", [])

    if strengths:
        for item in strengths:
            st.success(item)
    else:
        st.info("Tidak ada data.")

    # ==========================
    # KEKURANGAN
    # ==========================

    st.subheader("⚠️ Weaknesses")

    weaknesses = result.get("weaknesses", [])

    if weaknesses:
        for item in weaknesses:
            st.warning(item)
    else:
        st.info("Tidak ada data.")

    # ==========================
    # SARAN PERBAIKAN
    # ==========================

    st.subheader("🚀 Improvement Suggestions")

    suggestions = result.get(
        "improvement_suggestions",
        []
    )

    if suggestions:
        for item in suggestions:
            st.info(item)
    else:
        st.info("Tidak ada saran.")

    st.divider()

    # ==========================
    # MISSING POINTS
    # ==========================

    st.subheader("🎯 Key Missing Points")

    missing_points = result.get(
        "key_missing_points",
        []
    )

    if missing_points:
        for item in missing_points:
            st.error(item)
    else:
        st.success(
            "Tidak ada poin penting yang terlewat."
        )

    st.divider()

    # ==========================
    # FEEDBACK SUMMARY
    # ==========================

    st.subheader("📝 Feedback Summary")

    st.write(
        result.get(
            "feedback_summary",
            "No feedback available."
        )
    )

    st.divider()

    # ==========================
    # SAMPLE ANSWER
    # ==========================

    st.subheader("📚 Sample Better Answer")

    st.text_area(
        label="",
        value=result.get(
            "sample_answer",
            ""
        ),
        height=250,
        disabled=True
    )

    st.divider()

    # ==========================
    # METADATA
    # ==========================

    metadata = result.get(
        "metadata",
        {}
    )

    if metadata:

        st.subheader("ℹ️ Interview Information")

        col1, col2 = st.columns(2)

        with col1:
            st.write(
                f"**Position:** {metadata.get('position', '-')}"
            )
            st.write(
                f"**Level:** {metadata.get('level', '-')}"
            )

        with col2:
            st.write(
                f"**Question Type:** {metadata.get('question_type', '-')}"
            )
            st.write(
                f"**Answer Length:** {metadata.get('answer_length', '-')}"
            )