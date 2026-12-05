import unittest
from unittest.mock import patch
from main import select_job, experience, normalize, format_job, send

class Tests(unittest.TestCase):
    def job(self, **kw):
        return dict(title='Software Engineer',location='Hyderabad, India',
                    description='Python FastAPI SQL. 2 years experience. 4 LPA',
                    company='Example',url='https://example.com/apply',id='x') | kw
    def test_senior_above_6_excluded(self):
        self.assertIsNone(select_job(self.job(title='Senior Software Engineer', description='Python. 10+ years experience')))
    def test_senior_within_6_included(self):
        j=select_job(self.job(title='Senior Software Engineer',description='Python, 4-6 years experience'))
        self.assertIsNotNone(j)
        self.assertIn('4–6',j['experience'])
    def test_seven_plus_excluded(self):
        self.assertIsNone(select_job(self.job(title='Java Developer',description='7+ years experience')))
    def test_six_plus_included(self):
        self.assertIsNotNone(select_job(self.job(title='Python Developer',description='6+ years experience')))
    def test_unknown_years_excluded(self):
        self.assertIsNone(select_job(self.job(title='AI Engineer',description='Python and LLMs')))
    def test_one_year_included(self):
        self.assertIsNotNone(select_job(self.job(title='Python Developer',description='1 year experience')))
    def test_zero_years_excluded(self):
        self.assertIsNone(select_job(self.job(title='Java Developer',description='0 years experience')))
    def test_zero_to_two_included(self):
        self.assertIsNotNone(select_job(self.job(title='Backend Developer',description='0-2 years experience')))
    def test_zero_to_zero_excluded(self):
        self.assertIsNone(select_job(self.job(title='Frontend Developer',description='0-0 years experience')))
    def test_seven_to_ten_excluded(self):
        self.assertIsNone(select_job(self.job(title='AI Engineer',description='7-10 years experience')))
    def test_common_roles(self):
        for title in ('Python Developer', 'Java Developer', 'Backend Developer',
                      'Frontend Developer', 'Full Stack Engineer', 'AI Engineer',
                      'Software Engineer', 'QA Engineer', 'DevOps Engineer',
                      'Data Engineer', 'Machine Learning Engineer'):
            with self.subTest(title=title):
                self.assertIsNotNone(select_job(self.job(title=title,description='0-2 years experience')))
    def test_unrelated_roles_excluded(self):
        for title in ('Engineering Manager', 'IT Support Technician', 'Sales Manager'):
            with self.subTest(title=title):
                self.assertIsNone(select_job(self.job(title=title,description='Python, 2 years experience')))
    def test_max_daily_alerts(self):
        from main import CONFIG
        self.assertEqual(CONFIG['max_alerts'],30)
        self.assertEqual(CONFIG['max_experience_years'],6)
        self.assertEqual(CONFIG['min_experience_years'],1)
    def test_intern_without_years_excluded(self):
        self.assertIsNone(select_job(self.job(title='Software Engineering Intern',description='Python')))
    def test_salary_not_filtered(self):
        self.assertIsNotNone(select_job(self.job(description='2 years experience, 4 LPA')))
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
