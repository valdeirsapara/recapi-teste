from django.test import TestCase

from .models import Cliente

# Create your tests here.
class ClienteTestCase(TestCase):
    def test_create_cliente(self):

        cliente = Cliente.objects.create(nome='Teste', service_provider='hikvision')

        self.assertEqual(cliente.nome, 'Teste')
        self.assertEqual(cliente.service_provider, 'hikvision')

    def test_list_clientes(self):
        cliente = Cliente.objects.create(nome='Teste', service_provider='hikvision')
        cliente = Cliente.objects.create(nome='Teste 2', service_provider='hikvision')

        clientes = Cliente.objects.all()

        self.assertEqual(clientes.count(), 2)
        self.assertEqual(clientes.first().nome, 'Teste')
        self.assertEqual(clientes.last().nome, 'Teste 2')

    def test_search_clientes(self):
        cliente = Cliente.objects.create(nome='Teste', service_provider='hikvision')
        cliente = Cliente.objects.create(nome='Teste 2', service_provider='hikvision')

        clientes = Cliente.objects.filter(nome__icontains='Teste')

        self.assertEqual(clientes.count(), 2)
        self.assertEqual(clientes.first().nome, 'Teste')
        self.assertEqual(clientes.last().nome, 'Teste 2')