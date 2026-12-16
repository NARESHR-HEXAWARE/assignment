from pymongo import MongoClient
from pymongo.errors import PyMongoError
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import pyodbc
import time

SQL_CONNECTION = (r'DRIVER={ODBC Driver 17 for SQL Server};'
                  r'SERVER=.\SQLEXPRESS;DATABASE=Day17Tasks;Trusted_Connection=yes;')
MONGO_URI = 'mongodb://localhost:27017/'
DATABASE_NAME = 'LearningPlatformDB'

class FeedbackRepository:
    def __init__(self):
        self.client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000)
        self.db = self.client[DATABASE_NAME]
        self.feedback = self.db['feedback']
        self.activity_logs = self.db['activity_logs']

    def insert_feedback(self, document):
        return self.feedback.insert_one(document)

    def get_feedback(self, learner_id):
        return list(self.feedback.find({'learner_id': learner_id}, {'_id': 0}))

    def update_feedback(self, learner_id, rating):
        return self.feedback.update_one({'learner_id': learner_id}, {'$set': {'rating': rating}})

    def delete_feedback(self, learner_id):
        return self.feedback.delete_one({'learner_id': learner_id})

    def create_indexes(self):
        self.activity_logs.create_index([('learner_id', 1), ('activity', 1), ('course_name', 1)], unique=True)
        self.activity_logs.create_index('created_at', expireAfterSeconds=2592000)

    def close(self):
        self.client.close()

class LearnerDAO:
    def get_all_progress(self):
        connection = pyodbc.connect(SQL_CONNECTION, timeout=5)
        try:
            cursor = connection.cursor().execute('SELECT * FROM vw_learner_progress')
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
        finally:
            connection.close()

class LearnerService:
    def __init__(self, repository, dao):
        self.repository = repository
        self.dao = dao

    def get_learner_details(self):
        result = []
        for learner in self.dao.get_all_progress():
            feedback = self.repository.get_feedback(learner['learner_id'])
            result.append({'learner': learner, 'feedback': feedback})
        return result

def load_feedback(repository, learner_id):
    for attempt in range(3):
        try:
            return repository.get_feedback(learner_id)
        except PyMongoError as error:
            if attempt == 2:
                raise RuntimeError(f'Unable to load feedback for learner {learner_id}') from error
            time.sleep(1)

def main():
    repository = None
    try:
        repository = FeedbackRepository()
        repository.client.admin.command('ping')
        print('MongoDB connected successfully')
        print('\nTASK 1: Feedback CRUD')
        repository.insert_feedback({'learner_id': 101, 'course_name': 'Python', 'rating': 5, 'comments': 'Excellent course', 'created_at': datetime.now(timezone.utc)})
        print('Inserted feedback')
        print('Feedback:', repository.get_feedback(101))
        repository.update_feedback(101, 4)
        print('Updated feedback:', repository.get_feedback(101))
        print('\nTASK 2: Learner Progress and Feedback')
        service = LearnerService(repository, LearnerDAO())
        for item in service.get_learner_details():
            print(item)
        print('\nTASK 3: Creating Indexes')
        repository.create_indexes()
        print('Unique and TTL indexes created')
        print('\nTASK 4: Concurrent Feedback Loading')
        learner_ids = list(range(1, 51))
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(lambda learner_id: load_feedback(repository, learner_id), learner_ids))
        print('Learners processed:', len(results))
        print('Concurrent execution time:', round(time.perf_counter() - start, 4), 'seconds')
        print('\nTASK 5: Delete Feedback')
        result = repository.delete_feedback(101)
        print('Feedback deleted successfully' if result.deleted_count else 'Feedback not found')
    except (pyodbc.Error, PyMongoError, RuntimeError) as error:
        print('Operation failed:', error)
    finally:
        if repository is not None:
            repository.close()

if __name__ == '__main__':
    main()
