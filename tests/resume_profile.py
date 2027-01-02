"""Regression checks for hyperlinks, education evidence and profile question flow."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docx import Document
from docx.oxml import OxmlElement
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml.ns import qn
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, FloatObject, ArrayObject, TextStringObject
from resume_reader import document_links, read_upload
from resume_parts import split_resume
from resume_education import extract_education
from streamlit.testing.v1 import AppTest

TEXT = '''Synthetic Candidate
EDUCATION
Example Institute of Technology, New York Jan 2024 - Dec 2026
Master of Science in Computer Science, GPA: 3.7
Example University, Boston 2018 - 2022
Bachelor of Science in Mathematics
EXPERIENCE
Built Python services and SQL reports for internal users.
''' + 'Built tested documented Python services with SQL and Git. ' * 8


class ResumeRegression(unittest.TestCase):
    def test_pdf_annotation_and_docx_hyperlink_targets(self):
        with tempfile.TemporaryDirectory() as folder:
            pdf = Path(folder) / 'links.pdf'
            writer = PdfWriter()
            writer.add_blank_page(612, 792)
            for target in ('https://linkedin.com/in/example-candidate', 'https://github.com/example-candidate', 'javascript:alert(1)'):
                writer.add_annotation(0, DictionaryObject({NameObject('/Type'):NameObject('/Annot'),
                    NameObject('/Subtype'):NameObject('/Link'), NameObject('/Rect'):ArrayObject([FloatObject(n) for n in (0,0,100,20)]),
                    NameObject('/A'):DictionaryObject({NameObject('/S'):NameObject('/URI'),NameObject('/URI'):TextStringObject(target)})}))
            writer.write(pdf)
            links = document_links(str(pdf))
            self.assertEqual(len(links), 2)
            with patch('resume_reader.read_resume', return_value=(TEXT, None)):
                text, _, error = read_upload(str(pdf))
                self.assertIsNone(error)
                profile = split_resume(text)
                self.assertIn('linkedin.com/in/example-candidate', profile['linkedin'])
                self.assertIn('github.com/example-candidate', profile['github'])
            doc = Document()
            doc.add_paragraph(TEXT)
            for label, target in [('LinkedIn','https://www.linkedin.com/in/example-candidate'),('GitHub','https://github.com/example-candidate')]:
                paragraph = doc.add_paragraph()
                link = OxmlElement('w:hyperlink')
                link.set(qn('r:id'),doc.part.relate_to(target,RELATIONSHIP_TYPE.HYPERLINK,is_external=True))
                run=OxmlElement('w:r'); value=OxmlElement('w:t'); value.text=label; run.append(value); link.append(run); paragraph._p.append(link)
            file = Path(folder) / 'links.docx'; doc.save(file)
            text, _, error = read_upload(str(file))
            self.assertIsNone(error)
            self.assertTrue(split_resume(text)['github'])
            self.assertTrue(split_resume(text)['linkedin'])

    def test_education_order_and_unknown_fields(self):
        records = extract_education(split_resume(TEXT))
        self.assertEqual([row['degree'] for row in records], ["Master's degree", "Bachelor's degree"])
        self.assertEqual(records[0]['grad_year'], 2026)
        self.assertEqual(records[0]['field'], 'Computer Science')
        self.assertEqual(records[1]['school'], 'Example University, Boston')
        unknown = extract_education({'parts':{'education':'Bachelor of Science in Physics'}})[0]
        self.assertEqual(unknown['school'], '')
        self.assertIsNone(unknown['grad_year'])

    def test_inline_degrees_preserve_school_and_field(self):
        profile = {'parts': {'education': '• M.Sc Computer. It, Jain University, Bengaluru, 2024-2026\n• B.Sc Statistics & Data Science, GITAM University, Bengaluru, 2021-2024'}}
        records = extract_education(profile)
        self.assertEqual(records[0]['school'], 'Jain University')
        self.assertEqual(records[0]['field'], 'Computer. It')
        self.assertEqual(records[1]['school'], 'GITAM University')
        self.assertEqual(records[1]['field'], 'Statistics & Data Science')

    def test_education_confirmation_saves_resume_and_retains_other_answers(self):
        saved = {'school': 'Old school', 'relocate': 'Yes'}
        script = "from resume_education import education_review\nfrom resume_parts import split_resume\neducation_review('synthetic', split_resume(" + repr(TEXT) + "))"
        with patch('account.load_answers', side_effect=lambda user: dict(saved)), patch('account.save_answers', side_effect=lambda user, data: saved.update(data)):
            app = AppTest.from_string(script, default_timeout=15).run()
            self.assertFalse(app.exception)
            self.assertTrue(next(item for item in app.text_input if item.label == 'School or university').value.startswith('Example Institute'))
            app.checkbox[0].check()
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(saved['degree'], "Master's degree")
            self.assertEqual(saved['grad_year'], 2026)
            self.assertEqual(saved['relocate'], 'Yes')
            self.assertIn('Bachelor', saved['past_degree'])
            self.assertTrue(saved.get('education_resume_signature'))

    def test_profile_tap_continues_and_confirmed_education_is_skipped(self):
        source = Path('views/questions.py').read_text().split('# ---------- The page ----------')[0]
        saved = {}
        script = source + '\nshow_question("synthetic")\n'
        with patch('account.load_answers', side_effect=lambda user: dict(saved)), patch('account.save_answers', side_effect=lambda user, data: saved.update(data)), patch('account.current_user',return_value='synthetic'):
            app = AppTest.from_string(script, default_timeout=15)
            app.session_state['q_only'] = ['has_job','relocate']
            app.session_state['q_step'] = 0
            app.run()
            self.assertFalse(app.exception)
            app.button(key='q_has_job_No').click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any(b.key == 'q_relocate_Yes' for b in app.button))
            app.session_state['draft'] = {'education_resume_signature':'confirmed','degree':"Master's degree",'relocate':'No'}
            app.session_state['q_only'] = ['degree','travel']
            app.session_state['q_step'] = 0
            app.run()
            self.assertFalse(app.exception)
            self.assertTrue(any(b.key == 'q_travel_Yes' for b in app.button))
            app.session_state['q_selected'] = 'degree'
            app.run()
            self.assertFalse(app.exception)
            self.assertTrue(app.get('button_group'))


if __name__ == '__main__':
    unittest.main()
