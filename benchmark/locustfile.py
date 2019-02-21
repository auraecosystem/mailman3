from locust import HttpLocust, TaskSet, task
import random



def create_domain(client, auth, domain=None):
    domain = domain or 'example.org'
    response = client.post('/3.1/domains',
                           {"mail_host": domain,},
                           auth=auth)


def delete_domain(client, auth, domain=None):
    response = client.delete('/3.1/domains/{}'.format(domain or 'example.org'),
                             auth=auth)


class UserBehavior(TaskSet):

    auth = ('restadmin', 'restpass')

    def setup(self):
        # If the domain exists, delete it.
        response = self.client.get('/3.1/domains/example.org', auth=self.auth)
        if response.status_code == 404:
            # This means the domain doesn't exist. Good, we will create it and
            # return.
            create_domain(self.client, self.auth, 'example.org')
            return
        # Delete the domain and re-create it.
        delete_domain(self.client, self.auth, 'example.org')
        create_domain(self.client, self.auth, 'example.org')

    @task
    def test_create_lists(self):
        self.client.post(
            "/3.1/lists",
            {"fqdn_listname":"list-{}@example.org".format(random.randint(1, 100000000000000)),},
            auth=self.auth)

    def teardown():
        delete_domain(self.client, self.auth, 'example.org')


class TestSubscribeUser(TaskSet):

    @task
    def test_subscribe_users(self):
        pass

class TesUnsubscribeUser(TaskSet):

    @task
    def test_unsubscribe_users(self):
        pass

class TaskDeleteLists(TaskSet):

    @task
    def test_delete_lists(self):
        pass

class TaskSubscribeMultipleUsers(TaskSet):

    @task
    def test_multiple_subscribe_multiple_users(self):
        pass


class WebsiteUser(HttpLocust):
    task_set = UserBehavior
