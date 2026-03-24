# Copyright (C) 2026 by the Free Software Foundation, Inc.
#
# This file is part of GNU Mailman.
#
# GNU Mailman is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free
# Software Foundation, either version 3 of the License, or (at your option)
# any later version.
#
# GNU Mailman is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for
# more details.
#
# You should have received a copy of the GNU General Public License along with
# GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

"""REST batch endpoint tests."""

import unittest

from mailman.testing.helpers import call_api
from mailman.testing.layers import RESTLayer
from urllib.error import HTTPError


class TestBatch(unittest.TestCase):
    layer = RESTLayer

    def test_batch_success(self):
        json, response = call_api(
            'http://localhost:9001/3.1/system/batch',
            json={
                'operations': [
                    {
                        'method': 'POST',
                        'path': '/3.1/domains',
                        'body': {'mail_host': 'batch1.example.org'},
                    },
                    {
                        'method': 'POST',
                        'path': '/3.1/domains',
                        'body': {'mail_host': 'batch2.example.org'},
                    },
                ],
            },
            method='POST',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(json['results']), 2)
        self.assertEqual(json['results'][0]['status'], 201)
        self.assertEqual(json['results'][1]['status'], 201)
        _, response = call_api(
            'http://localhost:9001/3.1/domains/batch1.example.org')
        self.assertEqual(response.status_code, 200)
        _, response = call_api(
            'http://localhost:9001/3.1/domains/batch2.example.org')
        self.assertEqual(response.status_code, 200)

    def test_batch_failure_rolls_back(self):
        with self.assertRaises(HTTPError) as cm:
            call_api(
                'http://localhost:9001/3.1/system/batch',
                json={
                    'operations': [
                        {
                            'method': 'POST',
                            'path': '/3.1/domains',
                            'body': {'mail_host': 'rollback.example.org'},
                        },
                        {
                            'method': 'POST',
                            'path': '/3.1/domains',
                            'body': {'mail_host': 'rollback.example.org'},
                        },
                    ],
                },
                method='POST',
            )
        self.assertEqual(cm.exception.code, 400)
        self.assertEqual(cm.exception.reason['error']['operation_index'], 1)
        self.assertEqual(cm.exception.reason['error']['method'], 'POST')
        self.assertEqual(cm.exception.reason['error']['path'], '/3.1/domains')
        with self.assertRaises(HTTPError) as domain_error:
            call_api('http://localhost:9001/3.1/domains/rollback.example.org')
        self.assertEqual(domain_error.exception.code, 404)

    def test_batch_invalid_payload(self):
        with self.assertRaises(HTTPError) as cm:
            call_api(
                'http://localhost:9001/3.1/system/batch',
                json={},
                method='POST',
            )
        self.assertEqual(cm.exception.code, 400)
        self.assertEqual(
            cm.exception.reason, 'Missing required field: operations')

    def test_batch_invalid_method(self):
        with self.assertRaises(HTTPError) as cm:
            call_api(
                'http://localhost:9001/3.1/system/batch',
                json={
                    'operations': [
                        {'method': 'INVALID', 'path': '/3.1/domains'},
                    ],
                },
                method='POST',
            )
        self.assertEqual(cm.exception.code, 400)
        self.assertIn('unsupported method', cm.exception.reason)
