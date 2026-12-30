from icons import icon

FAQS = [
    ("Does Dhruva apply to jobs for me?",
     "When you run it on your own computer, yes: it fills in the company's form with your saved answers and your resume. "
     "It writes a resume for each job from your real facts, fills in the form and sends it in the background. When it is not sure about an answer, it shows you its answer and you press Confirm. Robot checks and email codes are always yours to do. "
     "On the public website it prepares your documents, and you apply on the company's page."),
    ("Which kinds of jobs does Dhruva work for?",
     "Dhruva is built for tech and IT jobs: software, AI and machine learning, data, cloud and DevOps, "
     "security, QA, product, design and IT support. Other fields, like sales or construction, are not "
     "supported yet, and we'd rather tell you than give you bad matches."),
    ("Where do the jobs come from?",
     "From the public job boards of hundreds of tech companies (Greenhouse, Lever and Ashby), checked again every "
     "hour. We can't cover every company in the world, and we keep adding more."),
    ("How is my match score calculated?",
     "Plain code, no AI. A skills dictionary finds the real skills in your resume and in each job, then counts "
     "how many of the job's skills you have. Same resume plus same job gives the same score, every time."),
    ("Will the tailored resume make things up?",
     "It must not. Gemini only rewrites your wording. Then our code checks its work for new skills, new numbers "
     "or changed contact details, and warns you. You also read it and tick a promise before downloading."),
    ("Is my resume stored?",
     "The file is read once and deleted right away. The words are saved in your private profile, so you don't have "
     "to upload it again. The jobs you prepare are saved too, with their documents and notes. You can delete your resume, your answers or your whole account any time."),
    ("Which AI does Dhruva use?",
     "Google Gemini, and only when you press Tailor, Prepare or Improve with AI. Your email and phone number are hidden before anything is sent."),
    ("Is it free?",
     "Yes. Dhruva is free to use right now."),
]

FAQ_CSS = """
<style>
.faq-wrap { display: grid; grid-template-columns: 0.8fr 1.4fr; gap: 3.5rem; margin: 5rem 0 4rem; align-items: start; }
.faq-side { position: sticky; top: 2rem; }
.faq-eyebrow { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.2em; color: #4338CA; text-transform: uppercase; }
.faq-title { font-family: 'Fraunces', Georgia, serif; font-size: 3.2rem; font-weight: 700; line-height: 1.02; color: #0F172A; margin: 0.6rem 0 1rem; letter-spacing: -0.02em; }
.faq-title em { font-style: italic; color: #4338CA; font-weight: 600; }
.faq-note { color: #64748B; font-size: 1rem; line-height: 1.6; }
.faq-list { border-top: 1px solid #E2DFD8; }
.faq-item { border-bottom: 1px solid #E2DFD8; }
.faq-item summary { list-style: none; cursor: pointer; display: flex; align-items: center; gap: 1.2rem; padding: 1.5rem 0.2rem; }
.faq-item summary::-webkit-details-marker { display: none; }
.faq-num { font-family: 'Fraunces', Georgia, serif; font-size: 0.95rem; color: #A5B4FC; min-width: 1.8rem; }
.faq-q { flex: 1; font-size: 1.2rem; font-weight: 600; color: #0F172A; letter-spacing: -0.01em; transition: color 0.2s; }
.faq-icon { width: 36px; height: 36px; border-radius: 999px; border: 1px solid #E2DFD8; display: flex; align-items: center; justify-content: center; color: #4338CA; background: white; transition: transform 0.3s ease, background 0.3s, color 0.3s; flex-shrink: 0; }
.faq-item summary:hover .faq-q { color: #4338CA; }
.faq-item[open] .faq-icon { transform: rotate(45deg); background: #4338CA; color: white; border-color: #4338CA; }
.faq-a { color: #475569; font-size: 1.02rem; line-height: 1.75; padding: 0 3.2rem 1.6rem 3.2rem; max-width: 46rem; }
.faq-item[open] .faq-a { animation: faqIn 0.35s ease; }
@keyframes faqIn { from { opacity: 0; transform: translateY(-6px); } to { opacity: 1; transform: none; } }
@media (max-width: 800px) {
  .faq-wrap { grid-template-columns: 1fr; gap: 1.5rem; }
  .faq-side { position: static; }
  .faq-title { font-size: 2.4rem; }
  .faq-a { padding: 0 0.5rem 1.4rem 3rem; }
}
</style>
"""


def faq_section_html():
    items = ""
    for number, (question, answer) in enumerate(FAQS, start=1):
        opened = " open" if number == 1 else ""
        items += (
            f"<details class='faq-item'{opened}>"
            f"<summary><span class='faq-num'>{number:02d}</span>"
            f"<span class='faq-q'>{question}</span>"
            f"<span class='faq-icon'>{icon('plus', 18)}</span></summary>"
            f"<div class='faq-a'>{answer}</div>"
            f"</details>"
        )
    return (
        FAQ_CSS
        + "<div class='faq-wrap'>"
        + "<div class='faq-side'><div class='faq-eyebrow'>FAQ</div>"
        + "<div class='faq-title'>Questions, <em>answered.</em></div>"
        + "<div class='faq-note'>Short, honest answers. No fine print, no surprises.</div></div>"
        + f"<div class='faq-list'>{items}</div>"
        + "</div>"
    )