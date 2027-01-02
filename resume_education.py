"""Extract education evidence and let applicants confirm it before form filling."""
import hashlib
import re

DEGREES = [
    ("PhD", r"\b(?:ph\.?\s*d\.?|doctor(?:ate)?(?:\s+of\s+philosophy)?)\b", 6),
    ("Master's degree", r"\b(?:master(?:['’]s)?(?:\s+of\s+\w+)?|m\.?\s*sc\.?|m\.?\s*s\.?|mba|m\.?\s*tech\.?)\b", 5),
    ("Bachelor's degree", r"\b(?:bachelor(?:['’]s)?(?:\s+of\s+\w+)?|b\.?\s*sc\.?|b\.?\s*s\.?|b\.?\s*a\.?|b\.?\s*tech\.?|b\.?\s*eng\.?)\b", 4),
    ("Associate degree", r"\bassociate(?:['’]s)?(?:\s+degree)?\b", 3),
    ("High school", r"\b(?:high\s+school|higher\s+secondary|secondary\s+school)\b", 2),
    ("Bootcamp or certificate", r"\b(?:bootcamp|diploma|certificate)\b", 1),
]
EDUCATION_KEYS = ('degree', 'school', 'field', 'grad_year', 'gpa', 'past_degree')
SCHOOL = re.compile(r'\b(?:university|college|institute|school|polytechnic)\b', re.I)


def extract_education(profile):
    source = profile.get('parts', {}).get('education', '')
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    records = []
    degree_lines = []
    for index, line in enumerate(lines):
        matches = [(name, rank) for name, pattern, rank in DEGREES if re.search(pattern, line, re.I)]
        if matches:
            degree_lines.append((index, max(matches, key=lambda item: item[1])))
    for offset, (index, (degree, rank)) in enumerate(degree_lines):
        line = lines[index]
        previous_degree = degree_lines[offset - 1][0] if offset else -1
        next_degree = degree_lines[offset + 1][0] if offset + 1 < len(degree_lines) else len(lines)
        school_index = index if SCHOOL.search(line) else None
        # A school immediately before a degree is the common resume layout.
        if school_index is None and index > previous_degree + 1 and SCHOOL.search(lines[index - 1]):
            school_index = index - 1
        if school_index is None:
            school_index = next((n for n in range(index + 1, next_degree) if SCHOOL.search(lines[n])), None)
        start = school_index if school_index is not None and school_index < index else index
        end = next_degree
        if offset + 1 < len(degree_lines) and end > index + 1 and SCHOOL.search(lines[end - 1]):
            end -= 1
        block = '\n'.join(lines[start:max(index + 1, end)])
        school_line = lines[school_index] if school_index is not None else ''
        school = re.split(r'\s+(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+)?(?:19|20)\d{2}\b|\s*[|•]\s*', school_line.lstrip(' •·-'), maxsplit=1, flags=re.I)[0].strip(' ,–-')
        if school_index == index:
            chunks = re.split(r'\s*[,;|•]\s*', school_line)
            school = next((chunk.strip() for chunk in chunks if SCHOOL.search(chunk)), '')
            if any(name == degree and re.search(pattern, school, re.I) for name, pattern, _ in DEGREES):
                school = ''
        field = re.search(r'\b(?:in|major(?:ing)?\s+in|major\s*:)\s+(.+?)(?=\s*[,|;]|$)', line, re.I)
        subject = field[1].strip() if field else ''
        if not subject:
            pattern = next(pattern for name, pattern, _ in DEGREES if name == degree)
            match = re.search(pattern, line, re.I)
            candidate = re.split(r'[,;|•]', line[match.end():], maxsplit=1)[0].strip(' .:–—-')
            if candidate and not SCHOOL.search(candidate) and not re.search(r'\b(?:19|20)\d{2}\b|\bGPA\b', candidate, re.I):
                subject = candidate
        years = re.findall(r'\b(?:19|20)\d{2}\b', block)
        gpa = re.search(r'\b(?:C?GPA)\s*[:=]?\s*(\d(?:\.\d+)?(?:\s*(?:/|out of)\s*\d+(?:\.\d+)?)?)', block, re.I)
        records.append({'degree':degree, 'school':school, 'field':subject,
                        'grad_year':int(years[-1]) if years else None, 'gpa':gpa[1] if gpa else '',
                        'evidence':block, 'rank':rank})
    records.sort(key=lambda row: (row['rank'], row['grad_year'] or 0), reverse=True)
    return records


def education_signature(profile):
    return hashlib.sha256(profile.get('parts', {}).get('education', '').encode()).hexdigest()


def education_review(user, profile):
    """Display editable resume evidence. Save application answers only on confirmation."""
    import streamlit as st
    from account import load_answers, save_answers
    from question_list import BY_KEY

    records = extract_education(profile)
    if not records:
        return False
    answers = load_answers(user)
    signature = education_signature(profile)
    confirmed = answers.get('education_resume_signature') == signature
    with st.expander('Education from your resume', expanded=not confirmed):
        st.caption('Review your highest and earlier qualifications. Include a degree you are currently studying for, and correct any details before confirming.')
        for index, record in enumerate(records):
            st.markdown(f"**{'Highest qualification' if index == 0 else 'Earlier qualification'}**")
            st.text(record['evidence'])
        highest = records[0]
        defaults = {key: answers.get(key) if confirmed else highest.get(key) or answers.get(key) for key in EDUCATION_KEYS}
        earlier = '; '.join(', '.join(str(row[key]) for key in ('degree','field','school','grad_year') if row.get(key)) for row in records[1:])
        with st.form('resume_education_review_' + signature[:12]):
            options = BY_KEY['degree']['options']
            degree = st.selectbox('Highest degree', options, index=options.index(defaults['degree']) if defaults['degree'] in options else 0)
            school = st.text_input('School or university', value=defaults['school'] or '')
            field = st.text_input('Field of study', value=defaults['field'] or '')
            year = st.text_input('Graduation year', value=str(defaults['grad_year'] or ''))
            gpa = st.text_input('GPA and scale', value=defaults['gpa'] or '')
            past = st.text_area('Earlier qualifications', value=answers.get('past_degree', earlier) if confirmed else earlier)
            correct = st.checkbox('I checked these education details and they are correct.', value=confirmed)
            submitted = st.form_submit_button('Confirm education', type='primary')
        if submitted:
            if not correct:
                st.error('Check the confirmation box after reviewing or editing the details.')
            elif year and (not re.fullmatch(r'\d{4}', year.strip()) or not 1950 <= int(year) <= 2100):
                st.error('Enter a four-digit graduation year, or leave it empty.')
            else:
                fresh = load_answers(user)
                fresh.update(degree=degree, school=school.strip(), field=field.strip(),
                             grad_year=int(year) if year.strip() else None, gpa=gpa.strip(), past_degree=past.strip(),
                             education_resume_signature=signature)
                save_answers(user, fresh)
                st.session_state.pop('draft', None)
                st.rerun()
        if confirmed:
            st.success('Education confirmed. These details are available for your applications.')
    return confirmed
