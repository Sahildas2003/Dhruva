"""Every question Dhruva asks. BASIC ones are asked right after sign-in, MORE ones are answered from My profile."""

STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
          "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas",
          "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi",
          "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
          "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
          "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
          "West Virginia", "Wisconsin", "Wyoming"]
SKIP = "Prefer not to say"
YES_NO = ["Yes", "No"]

# kind: "tap" = one big button, "many" = choose several, "pick" = choose one from a list, "type" = a number, "text" = words
BASIC = [
    {"key": "has_job", "group": "Pay and notice", "short": "Do you have a job now?", "kind": "tap", "options": YES_NO, "ask": "Do you have a job right now?", "why": "Companies often ask about your current job and notice period."},
    {"key": "current_pay", "group": "Pay and notice", "short": "Yearly pay now", "kind": "type", "money": True, "ask": "How much does it pay a year?", "why": "In US dollars. Type 0 if you'd rather leave it out.", "hint": "85,000", "only_if": ("has_job", "Yes")},
    {"key": "notice_days", "group": "Pay and notice", "short": "Notice period, in days", "kind": "type", "most": 365, "ask": "How many days' notice must you give?", "why": "Two weeks is 14 days. Type 0 if you can start right away.", "hint": "14", "only_if": ("has_job", "Yes")},
    {"key": "years", "group": "Pay and notice", "short": "Years of work", "kind": "type", "most": 50, "decimals": True, "ask": "How many years have you worked?", "why": "Internships count too. Six months is 0.5, and just starting is 0.", "hint": "0.5"},
    {"key": "pay_min", "group": "Pay and notice", "short": "Lowest yearly pay", "kind": "type", "money": True, "ask": "What's the lowest pay you'd accept?", "why": "Per year, in US dollars. You can type 80k.", "hint": "80,000"},
    {"key": "pay_max", "group": "Pay and notice", "short": "Yearly pay you hope for", "kind": "type", "money": True, "ask": "And the pay you're hoping for?", "why": "Per year, in US dollars. Aim for what you'd be happy with.", "hint": "110,000"},
    {"key": "work_styles", "group": "How you want to work", "short": "Where you like to work", "kind": "many", "options": ["Remote", "Hybrid", "In person"], "ask": "Where do you like to work?", "why": "Choose all that suit you."},
    {"key": "states", "group": "How you want to work", "short": "States", "kind": "states", "ask": "Which states would you work in?", "why": "Choose as many as you like. If you picked Remote, you can leave this empty."},
    {"key": "job_types", "group": "How you want to work", "short": "Kind of job", "kind": "many", "options": ["Full-time", "Internship", "Part-time", "Contract"], "ask": "What kind of job?", "why": "Choose all that suit you."},
    {"key": "relocate", "group": "How you want to work", "short": "Would you move?", "kind": "tap", "options": YES_NO, "ask": "Would you move to a new city?", "why": "For the right job, of course."},
    {"key": "us_authorized", "group": "Right to work", "short": "Allowed to work in the US?", "kind": "tap", "options": YES_NO, "ask": "Are you allowed to work in the United States?", "why": "Employers check this, so choose only what is true today."},
    {"key": "sponsorship", "group": "Right to work", "short": "Need visa sponsorship?", "kind": "tap", "options": YES_NO, "ask": "Will you need a company to sponsor a work visa?", "why": "Now or later. Employers check this one too."},
    {"key": "sponsor_now", "group": "Right to work", "short": "Need a sponsor to start?", "kind": "tap", "options": YES_NO, "ask": "Do you need a visa sponsor just to START working?", "why": "Some forms ask about today and the future separately. If your own work permit (like OPT) lets you start, choose No.", "only_if": ("sponsorship", "Yes")},
    {"key": "clearance", "group": "Right to work", "short": "Active security clearance?", "kind": "tap", "options": YES_NO, "ask": "Do you hold an active US security clearance?", "why": "It's a special approval for secret government work. Most people choose No."},
    {"key": "worked_gov", "group": "Right to work", "short": "Worked for a government?", "kind": "tap", "options": YES_NO, "ask": "Have you ever worked for a government?", "why": "Any country counts."},
    {"key": "optional", "group": "Optional", "short": "Optional questions", "kind": "optional", "ask": "Last one, and it's optional.", "why": "Many US applications ask these. Dhruva never uses them to score or rank jobs."},
]
MORE = [
    {"key": "start_when", "group": "Pay and notice", "short": "When you can start", "kind": "pick", "options": ["Right away", "In 2 weeks", "In 1 month", "In 2 to 3 months", "After I graduate"], "ask": "When could you start a new job?", "why": "Almost every application asks this."},
    {"key": "street", "group": "Address", "short": "Street", "kind": "text", "ask": "What's your street address?", "why": "Some forms ask for it. You can skip this.", "hint": "12 River Street, Apt 4"},
    {"key": "city", "group": "Address", "short": "City", "kind": "text", "ask": "Which city do you live in?", "why": "Companies use it to see if you're nearby.", "hint": "Jersey City"},
    {"key": "home_state", "group": "Address", "short": "State", "kind": "pick", "options": STATES + ["Outside the US"], "ask": "And which state?", "why": "Where you live today."},
    {"key": "zip", "group": "Address", "short": "ZIP code", "kind": "text", "ask": "What's your ZIP code?", "why": "The 5 numbers in your address.", "hint": "07302"},
    {"key": "degree", "group": "Education", "short": "Highest degree", "kind": "pick", "options": ["High school", "Associate degree", "Bachelor's degree", "Master's degree", "PhD", "Bootcamp or certificate"], "ask": "What's your highest degree?", "why": "Include the one you're studying for now."},
    {"key": "school", "group": "Education", "short": "School", "kind": "text", "ask": "Which school is it from?", "why": "The full name, the way it's written on your degree.", "hint": "Stevens Institute of Technology"},
    {"key": "field", "group": "Education", "short": "Field of study", "kind": "text", "ask": "What did you study?", "why": "Your major or main subject.", "hint": "Machine Learning"},
    {"key": "grad_year", "group": "Education", "short": "Graduation year", "kind": "type", "least": 1950, "most": 2040, "plain": True, "ask": "What year do you graduate?", "why": "Or the year you already did.", "hint": "2026"},
    {"key": "gpa", "group": "Education", "short": "GPA", "kind": "text", "ask": "What's your GPA?", "why": "Write the scale too. Skip it if you'd rather not share.", "hint": "3.6 out of 4"},
    {"key": "past_degree", "group": "Education", "short": "Earlier degree", "kind": "text", "ask": "Do you have an earlier degree?", "why": "The degree, school and year in one line.", "hint": "BSc Mathematics, GITAM, 2023"},
    {"key": "school_scores", "group": "Education", "short": "10th and 12th scores", "kind": "text", "ask": "Your 10th and 12th class scores?", "why": "Mostly asked by companies in India. Skip it if it doesn't fit you.", "hint": "91 and 87"},
    {"key": "office_days", "group": "How you want to work", "short": "Office days a week", "kind": "pick", "options": ["0", "1", "2", "3", "4", "5"], "ask": "How many days a week could you be in an office?", "why": "Hybrid jobs nearly always ask."},
    {"key": "travel", "group": "How you want to work", "short": "Would you travel for work?", "kind": "tap", "options": YES_NO, "ask": "Would you travel for work?", "why": "Now and then, to meet a team or a customer."},
    {"key": "transport", "group": "How you want to work", "short": "Own way to get to work?", "kind": "tap", "options": YES_NO, "ask": "Can you get to work by yourself?", "why": "By car, bike or public transport."},
    {"key": "spoken", "group": "Often asked", "short": "Languages", "kind": "text", "ask": "Which languages do you speak?", "why": "Say how well you speak each one.", "hint": "English fluent, Hindi fluent"},
    {"key": "heard_from", "group": "Often asked", "short": "How you find jobs", "kind": "pick", "options": ["LinkedIn", "Company website", "Job board", "A friend", "University", "Other"], "ask": "How do you usually find jobs?", "why": "Forms ask \"How did you hear about us?\""},
    {"key": "biggest_team", "group": "Often asked", "short": "Biggest team you managed", "kind": "type", "most": 10000, "ask": "How big was the largest team you managed?", "why": "Type 0 if you haven't managed people yet.", "hint": "0"},
    {"key": "non_compete", "group": "Often asked", "short": "Non-compete agreement?", "kind": "tap", "options": YES_NO, "ask": "Are you under a non-compete agreement?", "why": "A paper that stops you from joining certain companies. Most people choose No."},
    {"key": "relatives", "group": "Often asked", "short": "Relatives at these companies?", "kind": "tap", "options": YES_NO, "ask": "Do you have relatives where you usually apply?", "why": "If this is different for one company, answer it on that form."},
    {"key": "interviewed", "group": "Often asked", "short": "Interviewed there recently?", "kind": "tap", "options": YES_NO, "ask": "Have you interviewed with these companies in the last 6 months?", "why": "If this is different for one company, answer it on that form."},
]
OPTIONAL = {
    "gender": ("Gender", [SKIP, "Woman", "Man", "Non-binary"]),
    "ethnicity": ("Race or ethnicity", [SKIP, "American Indian or Alaska Native", "Asian", "Black or African American",
                                        "Hispanic or Latino", "Middle Eastern or North African",
                                        "Native Hawaiian or Pacific Islander", "White", "Two or more"]),
    "veteran": ("Are you a protected veteran?", [SKIP, "Yes", "No"]),
    "disability": ("Do you have a disability?", [SKIP, "Yes", "No"]),
}

GROUPS = ["Pay and notice", "Right to work", "Education", "Address", "How you want to work", "Often asked"]
BY_KEY = {question["key"]: question for question in BASIC + MORE}


def is_asked(question, answers):
    # Pay and notice are only asked when the person has a job
    return "only_if" not in question or answers.get(question["only_if"][0]) == question["only_if"][1]


def is_answered(question, answers):
    value = answers.get(question["key"])
    return value is not None and value != "" and (value != [] or question["key"] == "states")


def show_answer(question, answers):
    # How an answer looks on the profile
    value = answers.get(question["key"])
    if isinstance(value, list):
        return ", ".join(value) or "Any"
    if question.get("money"):
        return f"${value:,}"
    return f"{value:g}" if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)
