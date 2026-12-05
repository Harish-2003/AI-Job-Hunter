import unittest
from unittest.mock import patch
from main import select_job, experience, normalize, format_job, send

class Tests(unittest.TestCase):
    def job(self, **kw):
        return dict(title='Software Engineer',location='Hyderabad, India',
                    description='Python FastAPI SQL. 10+ years experience. 4 LPA',
                    company='Example',url='https://example.com/apply',id='x') | kw
    def test_senior(self):
        j=select_job(self.job(title='Senior Software Engineer'))
        self.assertIsNotNone(j)
        self.assertIn('10+',j['experience'])
    def test_intern(self):
        self.assertIsNotNone(select_job(self.job(title='Software Engineering Intern',description='Python')))
    def test_salary_not_filtered(self):
        self.assertIsNotNone(select_job(self.job(description='4 LPA')))
    def test_foreign(self):
        self.assertIsNone(select_job(self.job(location='London')))
    def test_non_tech(self):
        self.assertIsNone(select_job(self.job(title='Marketing Associate')))
    def test_skills(self):
        self.assertIn('FastAPI',select_job(self.job())['skills'])
    def test_years_range(self):
        self.assertEqual(experience('Backend Developer','3-5 years of experience'),'3–5 years (mentioned)')
    def test_years_unknown(self):
        self.assertEqual(experience('Software Developer','Build tools'),'Not specified')
    def test_no_scores(self):
        self.assertNotIn('score',format_job(select_job(self.job())))
    def test_view_only(self):
        with patch.dict('os.environ', {'TELEGRAM_CHAT_ID': '12345'}), patch('main.telegram') as api:
            send('test',[[{'text':'View Job','url':'https://example.com'}]])
            self.assertEqual(api.call_args.args[1]['reply_markup']['inline_keyboard'],[[{'text':'View Job','url':'https://example.com'}]])
    def test_greenhouse(self):
        j=normalize('greenhouse','test',{'title':'Developer','location':{'name':'India'},'content':'&lt;p&gt;Python&lt;/p&gt;','absolute_url':'https://example.com/job'})
        self.assertIn('Python',j['description'])
    def test_lever(self):
        j=normalize('lever','test',{'text':'Developer','categories':{'location':'India'},'hostedUrl':'https://example.com/job'})
        self.assertEqual(j['location'],'India')
    def test_ashby(self):
        j=normalize('ashby','test',{'title':'Developer','location':'India','jobUrl':'https://example.com/job'})
        self.assertEqual(j['title'],'Developer')
if __name__=='__main__': unittest.main()
