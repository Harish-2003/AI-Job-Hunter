import unittest
from main import rank, normalize
class Tests(unittest.TestCase):
    def job(self, **kw):
        return dict(title='Software Engineer',location='Hyderabad, India',description='Python FastAPI SQL',**{}) | kw
    def test_match(self): self.assertEqual(rank(self.job())['score'],61)
    def test_foreign(self): self.assertIsNone(rank(self.job(location='London')))
    def test_salary(self): self.assertIsNone(rank(self.job(description='8 LPA')))
    def test_unknown(self): self.assertIsNotNone(rank(self.job()))
    def test_senior(self): self.assertIsNone(rank(self.job(title='Senior Software Engineer')))
    def test_greenhouse(self):
        j=normalize('greenhouse','test',{'title':'Developer','location':{'name':'India'},'content':'&lt;p&gt;Python&lt;/p&gt;','absolute_url':'https://example.com/job'})
        self.assertIn('Python',j['description'])
    def test_lever(self):
        j=normalize('lever','test',{'text':'Developer','categories':{'location':'India'},'hostedUrl':'https://example.com/job'})
        self.assertEqual(j['location'],'India')
    def test_ashby(self):
        j=normalize('ashby','test',{'title':'Developer','location':'India','jobUrl':'https://example.com/job'})
        self.assertEqual(j['title'],'Developer')
