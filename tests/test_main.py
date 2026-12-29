import unittest
from unittest.mock import patch
from main import select_job, experience, normalize, format_job, send, unique_companies_ordered, preferred_experience_year

class Tests(unittest.TestCase):
    def job(self, **kw):
        return dict(title='Software Engineer',location='Hyderabad, India',
                    description='Python FastAPI SQL. 2 years experience. 4 LPA',
                    company='Example',url='https://example.com/apply',id='x') | kw
    def test_senior_above_6_included(self):
        self.assertIsNotNone(select_job(self.job(title='Senior Software Engineer', description='Python. 10+ years experience')))
    def test_senior_within_6_included(self):
        j=select_job(self.job(title='Senior Software Engineer',description='Python, 4-6 years experience'))
        self.assertIsNotNone(j)
        self.assertIn('4–6',j['experience'])
    def test_seven_plus_included(self):
        self.assertIsNotNone(select_job(self.job(title='Java Developer',description='7+ years experience')))
    def test_six_plus_included(self):
        self.assertIsNotNone(select_job(self.job(title='Python Developer',description='6+ years experience')))
    def test_unknown_years_included(self):
        self.assertIsNotNone(select_job(self.job(title='AI Engineer',description='Python and LLMs')))
    def test_one_year_included(self):
        self.assertIsNotNone(select_job(self.job(title='Python Developer',description='1 year experience')))
    def test_zero_years_included(self):
        self.assertIsNotNone(select_job(self.job(title='Java Developer',description='0 years experience')))
    def test_zero_to_two_included(self):
        self.assertIsNotNone(select_job(self.job(title='Backend Developer',description='0-2 years experience')))
    def test_zero_to_zero_included(self):
        self.assertIsNotNone(select_job(self.job(title='Frontend Developer',description='0-0 years experience')))
    def test_seven_to_ten_included(self):
        self.assertIsNotNone(select_job(self.job(title='AI Engineer',description='7-10 years experience')))
    def test_common_roles(self):
        for title in ('Python Developer', 'Java Developer', 'Backend Developer',
                      'Frontend Developer', 'Full Stack Engineer', 'AI Engineer',
                      'Software Engineer', 'QA Engineer', 'DevOps Engineer',
                      'Data Engineer', 'Machine Learning Engineer'):
            with self.subTest(title=title):
                self.assertIsNotNone(select_job(self.job(title=title,description='0-2 years experience')))
    def test_unrelated_roles_excluded(self):
        for title in ('Sales Manager', 'IT Recruiter', 'Software Sales Executive', 'Marketing Manager', 'HR Manager'):
            with self.subTest(title=title):
                self.assertIsNone(select_job(self.job(title=title,description='Python, 2 years experience')))
    def test_broad_it_roles(self):
        for title in ('IT Support Technician', 'Help Desk Analyst', 'Network Administrator',
                      'Cybersecurity Analyst', 'Database Administrator', 'Data Analyst',
                      'Business Analyst', 'UX Designer', 'Product Manager',
                      'Scrum Master', 'Engineering Manager', 'Technical Writer',
                      'ServiceNow Consultant', 'Systems Administrator', 'Technology Consultant'):
            with self.subTest(title=title):
                self.assertIsNotNone(select_job(self.job(title=title)))

    def test_india_beyond_metros(self):
        for location in ('Srikakulam', 'Dhanbad', 'Guwahati', 'Andhra Pradesh',
                         'Srinagar', 'Mangaluru', 'Rourkela', 'IN'):
            with self.subTest(location=location):
                self.assertIsNotNone(select_job(self.job(location=location)))

    def test_company_fallback_and_global_order(self):
        jobs = [
            self.job(id='a0',company='Capgemini',description='0 years experience',url='https://example.com/broken'),
            self.job(id='a5',company='Capgemini India Job Search',description='5 years experience'),
            self.job(id='b1',company='Other',description='1 year experience'),
        ]
        valid = lambda url: not url.endswith('/broken')
        self.assertEqual([j['id'] for j in unique_companies_ordered(jobs, 1, check_link=valid)], ['b1'])
        self.assertEqual([j['id'] for j in unique_companies_ordered(jobs, check_link=valid)], ['b1','a5'])
        self.assertEqual(len(unique_companies_ordered(jobs)), 2)

    def test_max_daily_alerts(self):
        from main import CONFIG
        self.assertEqual(CONFIG['max_alerts'],50)
        self.assertEqual(CONFIG['max_instagram_jobs'],30)
        self.assertNotIn('max_experience_years', CONFIG)
        self.assertNotIn('min_experience_years', CONFIG)
    def test_intern_without_years_included(self):
        self.assertIsNotNone(select_job(self.job(title='Software Engineering Intern',description='Python')))
    def test_salary_not_filtered(self):
        self.assertIsNotNone(select_job(self.job(description='2 years experience, 4 LPA')))
    def test_foreign(self):
        self.assertIsNone(select_job(self.job(location='London')))

    def test_india_city_and_remote_india_included(self):
        for location in ('Bengaluru, India', 'Hyderabad, Telangana', 'Pune', 'Remote - India'):
            with self.subTest(location=location):
                self.assertIsNotNone(select_job(self.job(location=location)))

    def test_unknown_or_global_location_excluded(self):
        for location in ('', 'Remote', 'Anywhere', 'Worldwide', 'Not specified', None):
            with self.subTest(location=location):
                self.assertIsNone(select_job(self.job(location=location)))

    def test_foreign_country_takes_precedence_over_city(self):
        self.assertIsNone(select_job(self.job(location='Hyderabad, USA')))
        self.assertIsNone(select_job(self.job(location='London, UK')))
        self.assertIsNotNone(select_job(self.job(location='India / United States')))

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
    def test_startup_directory_unknown_experience(self):
        j = self.job(title='Data Engineer', description='Python and SQL',
                     source='Hyderabad Startups Map',
                     experience_unspecified=True)
        selected = select_job(j)
        self.assertIsNotNone(selected)
        self.assertIn('Not specified', selected['experience'])

    def test_startup_directory_includes_unknown_senior(self):
        j = self.job(title='Senior Frontend Engineer', description='React',
                     source='Hyderabad Startups Map',
                     experience_unspecified=True)
        self.assertIsNotNone(select_job(j))

    def test_sap_roles(self):
        for title in ('SAP Consultant', 'SAP ABAP Developer', 'SAP FICO Consultant',
                      'SAP Basis Engineer', 'ABAP Developer'):
            with self.subTest(title=title):
                self.assertIsNotNone(select_job(self.job(title=title)))

    def test_ai_agent_roles(self):
        for title in ('AI Agent Engineer', 'Agentic AI Developer', 'AI Agents Developer'):
            with self.subTest(title=title):
                self.assertIsNotNone(select_job(self.job(title=title)))

    def test_one_company_per_digest(self):
        jobs = [
            self.job(id='a',company='Stripe',description='3 years experience'),
            self.job(id='b',company='stripe',description='2 years experience'),
            self.job(id='c',company='OpenAI',description='2 years experience'),
        ]
        selected = unique_companies_ordered(jobs, 30, day='2026-12-06')
        self.assertEqual(len(selected), 2)
        self.assertEqual({j['company'].casefold() for j in selected}, {'stripe', 'openai'})
        self.assertEqual(set(j['id'] for j in selected), {'b', 'c'})

    def test_jobs_sorted_ascending_by_experience(self):
        jobs = [
            self.job(id='five',company='Alpha',description='5 years experience'),
            self.job(id='one',company='Beta',description='1 year experience'),
            self.job(id='three',company='Gamma',description='3 years experience'),
            self.job(id='two',company='Delta',description='2 years experience'),
            self.job(id='range',company='Epsilon',description='1-3 years experience'),
        ]
        selected = unique_companies_ordered(jobs)
        self.assertEqual([j['id'] for j in selected], ['one','range','two','three','five'])

    def test_never_fills_remaining_slots_with_repeat_companies(self):
        jobs = [
            self.job(id='a1', company='Alpha', description='2 years experience'),
            self.job(id='a2', company='Alpha', description='3 years experience'),
            self.job(id='a3', company='Alpha', description='4 years experience'),
            self.job(id='b1', company='Beta', description='2 years experience'),
            self.job(id='b2', company='Beta', description='3 years experience'),
        ]
        chosen = unique_companies_ordered(jobs, limit=4, day='2026-12-06')
        self.assertEqual(len(chosen), 2)
        self.assertEqual({j['company'] for j in chosen}, {'Alpha','Beta'})
        self.assertEqual({j['id'] for j in chosen}, {'a1','b1'})

    def test_daily_randomization_is_stable_and_rotates(self):
        jobs = [self.job(id=str(i), company=f'Company {i}',
                         description='2 years experience') for i in range(25)]
        day1 = unique_companies_ordered(jobs, limit=20, day='2026-12-06')
        day1_repeat = unique_companies_ordered(jobs, limit=20, day='2026-12-06')
        day2 = unique_companies_ordered(jobs, limit=20, day='2026-12-07')
        self.assertEqual([j['id'] for j in day1], [j['id'] for j in day1_repeat])
        self.assertNotEqual([j['id'] for j in day1], [j['id'] for j in day2])

    def test_one_company_not_repeated_when_enough_distinct_companies(self):
        jobs = [self.job(id=f'alpha{i}', company='Alpha',
                         description='2 years experience') for i in range(12)]
        jobs += [self.job(id=str(i), company=f'Other {i}',
                          description='3 years experience') for i in range(10)]
        chosen = unique_companies_ordered(jobs, limit=10, day='2026-12-06')
        self.assertEqual(len(chosen), 10)
        self.assertEqual(len({j['company'] for j in chosen}), 10)

    def test_fresher_jobs_rank_before_one_year_jobs(self):
        jobs = [
            self.job(id='zero',company='Zero Ltd',description='0 years experience'),
            self.job(id='two',company='Two Ltd',description='2 years experience'),
            self.job(id='one',company='One Ltd',description='1 year experience'),
        ]
        selected = unique_companies_ordered(jobs, day='2026-12-06')
        self.assertEqual([j['id'] for j in selected], ['zero','one','two'])

    def test_unknown_experience_sorted_last(self):
        jobs = [
            self.job(id='unknown', company='UnknownCo', description='No requirement given'),
            self.job(id='fresher', company='FresherCo', description='0 years experience'),
            self.job(id='senior', company='SeniorCo', description='12 years experience'),
            self.job(id='intern', company='InternCo', title='Software Engineering Intern', description='No requirement'),
        ]
        selected = unique_companies_ordered(jobs, day='2026-12-06')
        self.assertEqual(set(j['id'] for j in selected[:2]), {'fresher', 'intern'})
        self.assertEqual([j['id'] for j in selected[2:]], ['senior', 'unknown'])

    def test_invalid_application_url_rejected(self):
        self.assertIsNone(select_job(self.job(url='http://example.com/job')))
        self.assertIsNone(select_job(self.job(url='not-a-url')))

    def test_no_job_title_rejected(self):
        self.assertIsNone(select_job(self.job(title='')))

    def test_diversity_first_then_global_ascending_order(self):
        jobs = [
            self.job(id='alpha0', company='Alpha', description='0 years experience'),
            self.job(id='alpha1', company='Alpha', description='1 year experience'),
            self.job(id='beta5', company='Beta', description='5 years experience'),
        ]
        chosen = unique_companies_ordered(jobs, limit=3, day='2026-12-06')
        self.assertEqual([j['id'] for j in chosen], ['alpha0','beta5'])
        self.assertEqual(len(set(j['company'] for j in chosen)), 2)
        two = unique_companies_ordered(jobs, limit=2, day='2026-12-06')
        self.assertEqual({j['company'] for j in two}, {'Alpha','Beta'})

    def test_company_limit(self):
        jobs = [self.job(id=str(i),company=f'Company{i}',description='2 years experience') for i in range(40)]
        self.assertEqual(len(unique_companies_ordered(jobs, 30)), 30)

    def test_config_has_sap(self):
        from main import CONFIG
        self.assertIn('SAP', CONFIG['skills'])
        self.assertNotIn('preferred_experience_years', CONFIG)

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
