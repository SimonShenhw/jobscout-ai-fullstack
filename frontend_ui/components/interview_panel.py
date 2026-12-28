"""
[ZH] 面试准备面板组件（包含问题展示和聊天）
[EN] Interview prep panel (questions display + chat)
"""
import streamlit as st
from api_client import get_interview_feedback


CATEGORY_COLORS = {
    "Technical":     ("#DBEAFE", "#1E40AF"),
    "Behavioral":    ("#FEF3C7", "#92400E"),
    "Role-Specific": ("#E0E7FF", "#3730A3"),
}


def _render_question(idx: int, q: dict | str) -> None:
    """[ZH] 渲染单道面试题 / [EN] Render a single interview question."""
    if isinstance(q, dict):
        category = q.get("category", "General")
        question = q.get("question", str(q))
        rationale = q.get("rationale", "")
    else:
        category, question, rationale = "General", str(q), ""

    bg, fg = CATEGORY_COLORS.get(category, ("#F3F4F6", "#374151"))

    st.markdown(
        f"<div style='background:white; border:1px solid #E5E7EB;"
        f" border-radius:10px; padding:12px 16px; margin-bottom:10px;'>"
        f"<span style='background:{bg}; color:{fg}; padding:2px 10px;"
        f" border-radius:12px; font-size:0.75rem; font-weight:600;'>"
        f"{category}</span>"
        f"<p style='margin:8px 0 4px; font-size:0.92rem; color:#1E1E2E;'>"
        f"<strong>Q{idx}:</strong> {question}</p>"
        f"<p style='margin:0; font-size:0.8rem; color:#6B7280; font-style:italic;'>"
        f"{rationale}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _find_prep_for_job(interview_prep: list, job: dict, occurrence: int = 0) -> dict | None:
    """[ZH] 查找指定岗位的面试题 / [EN] Find prep matching the given job."""
    for prep in interview_prep:
        if (prep.get("company") == job.get("company")
                and prep.get("job_title") == job.get("job_title")):
            if occurrence == 0:
                return prep
            occurrence -= 1
    return None


def render_interview_panel(jobs: list, interview_prep: list) -> None:
    """[ZH] 渲染面试准备面板 / [EN] Render the interview prep panel."""
    st.markdown("## 🎤 Interview Prep")

    selected_index = st.selectbox(
        "Select a job to practice for:", range(len(jobs)), key="practice_job",
        format_func=lambda i: f"{i + 1}. {jobs[i].get('company', '')} — {jobs[i].get('job_title', '')}",
        label_visibility="collapsed",
    )
    sel = jobs[selected_index]
    st.session_state.selected_job = sel
    switched = st.session_state.get("chat_job_index") != selected_index
    if switched:
        st.session_state.chat_job_index = selected_index
        st.session_state.question_index = 0
        st.session_state.chat_history = []

    # [ZH] 显示选中岗位上下文 / [EN] Show selected job context
    st.markdown(
        f"<div style='background:#F0EDFF; border-radius:10px; padding:12px 16px;"
        f" font-size:0.88rem; color:#4338CA; margin-bottom:1rem;'>"
        f"Preparing questions for <strong>{sel.get('job_title', '')}</strong> "
        f"at <strong>{sel.get('company', '')}</strong>"
        f"</div>",
        unsafe_allow_html=True,
    )

    occurrence = sum(
        job.get("company") == sel.get("company") and job.get("job_title") == sel.get("job_title")
        for job in jobs[:selected_index]
    )
    prep_for_job = _find_prep_for_job(interview_prep, sel, occurrence)
    questions = (prep_for_job or {}).get("questions") or []

    if prep_for_job:
        # [ZH] 候选人亮点 / [EN] Candidate highlights
        highlights = prep_for_job.get("candidate_highlights", [])
        if highlights:
            st.markdown("**Candidate Highlights:**")
            for h in highlights:
                st.markdown(f"- {h}")

        # [ZH] 完整面试题 / [EN] Full interview questions
        if questions:
            st.markdown("**Interview Questions:**")
            for idx, q in enumerate(questions, 1):
                _render_question(idx, q)

    if not questions:
        st.info("No questions were generated for this job. Try searching again.")
        return

    # [ZH] 聊天界面 / [EN] Chat interface
    texts = [q.get("question", str(q)) if isinstance(q, dict) else str(q) for q in questions]
    if not st.session_state.chat_history:
        st.session_state.chat_history.append({"role": "assistant", "content": texts[0]})
    _render_chat(sel, texts, switched)


def _render_chat(selected_job: dict, questions: list, switched: bool) -> None:
    """[ZH] 渲染聊天界面 / [EN] Render the chat interface."""
    st.markdown("## 💬 Interview Chat")
    st.caption("Answer the questions below to practice for your interview.")

    for msg in st.session_state.chat_history:
        with st.chat_message(
            msg["role"],
            avatar="🤖" if msg["role"] == "assistant" else "👤",
        ):
            st.write(msg["content"])

    index = st.session_state.question_index
    done = index >= len(questions)
    # [ZH] 答完也留着输入框，撤掉它页面会跳回顶部
    # [EN] Keep the box after the last answer. Removing it makes the page jump to the top.
    user_answer = st.chat_input("Type your answer here...", disabled=done)
    # [ZH] 跟换岗位一起到的答案是答上一个岗位的，不评
    # [EN] An answer that arrives together with a job switch was for the previous job.
    if user_answer and not done and not switched:
        st.session_state.chat_history.append(
            {"role": "user", "content": user_answer}
        )

        with st.spinner("🤔 Analyzing your answer..."):
            feedback = get_interview_feedback(
                question=questions[index],
                answer=user_answer,
                job_title=selected_job.get("job_title", ""),
                company=selected_job.get("company", ""),
            )

        score = feedback.get("score")
        feedback_text = feedback.get("feedback", "")
        if feedback.get("status") != "success" or score is None:
            st.session_state.chat_history.append({"role": "assistant", "content": feedback_text})
            st.rerun()
            return

        score_emoji = "🌟" if score >= 8 else "👍" if score >= 6 else "💡"

        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": f"{score_emoji} **Score: {score}/10**\n\n{feedback_text}",
            }
        )
        index += 1
        st.session_state.question_index = index
        next_message = questions[index] if index < len(questions) else "Interview complete!"
        st.session_state.chat_history.append({"role": "assistant", "content": next_message})
        st.rerun()
