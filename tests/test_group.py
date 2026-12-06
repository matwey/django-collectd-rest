try:
	from django.urls import reverse
except ImportError:
	from django.core.urlresolvers import reverse
from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APIClient
from collectd_rest.models import Graph, GraphGroup, GraphGranularity

class GraphGroupTest(TestCase):
	def setUp(self):
		self.client = APIClient()
	
	def test_group_create1(self):
		url = reverse('graphgroup-list')
		response = self.client.post(url, {
			'title': "The Group",
			'name': 'group1'}, format='json')
		self.assertEqual(response.status_code, status.HTTP_201_CREATED)
		group1 = GraphGroup.objects.get(name="group1")
	def test_group_create2(self):
		url = reverse('graphgroup-list')
		# title is missed here
		response = self.client.post(url, {
			'name': 'group2'}, format='json')
		self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
		# name is missed here
		response = self.client.post(url, {
			'title': 'The Group'}, format='json')
		self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
	def test_group_list1(self):
		group = GraphGroup.objects.create(name="group1", title="Group 1")
		granularity = GraphGranularity.objects.get(name='default')
		graph = Graph.objects.create(name="graph1", title="Graph 1", command="format", group=group, granularity=granularity)

		url = reverse('graphgroup-list')
		response = self.client.get(url)
		self.assertEqual(response.status_code, status.HTTP_200_OK)
		json = response.json()
		self.assertEqual(len(json), 1)

	def test_group_graph_command_visibility(self):
		group = GraphGroup.objects.create(name="group1", title="Group 1")
		granularity = GraphGranularity.objects.get(name='default')
		graphs = [
			Graph.objects.create(name="graph1", title="Graph 1", command="command1", group=group, granularity=granularity),
			Graph.objects.create(name="graph2", title="Graph 2", command="command2", group=group, granularity=granularity),
		]
		user = User.objects.create(username='gendalf')

		for authenticated in (False, True):
			self.client = APIClient()
			if authenticated:
				self.client.force_authenticate(user=user)
			for detail in (False, True):
				with self.subTest(authenticated=authenticated, detail=detail):
					url = reverse('graphgroup-detail', args=[group.name]) if detail else reverse('graphgroup-list')
					response = self.client.get(url)
					self.assertEqual(response.status_code, status.HTTP_200_OK)
					data = response.json() if detail else response.json()[0]
					self.assertEqual(len(data['graphs']), len(graphs))
					for graph_data in data['graphs']:
						graph = next(graph for graph in graphs if graph.id == graph_data['id'])
						graph_response = self.client.get(reverse('graph-detail', args=[graph.id]))
						self.assertEqual(graph_response.status_code, status.HTTP_200_OK)
						self.assertEqual(graph_data, graph_response.json())
						if authenticated:
							self.assertEqual(graph_data['command'], graph.command)
						else:
							self.assertNotIn('command', graph_data)
