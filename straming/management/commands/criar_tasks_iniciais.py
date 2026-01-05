"""
Management command para criar as tasks periódicas iniciais do Celery Beat.

Este script cria as seguintes tasks periódicas:
- verificar_e_manter_streamings: Verifica e mantém streamings ativos (padrão: a cada 5 minutos)
- sincronizar_cameras_hikvision: Sincroniza câmeras da Hikvision (padrão: a cada 1 hora)
- sincronizar_clientes_hikvision: Sincroniza clientes da Hikvision (padrão: a cada 1 hora)

Uso:
    python manage.py criar_tasks_iniciais
    python manage.py criar_tasks_iniciais --update  # Atualiza tasks existentes
"""

from django.core.management.base import BaseCommand
from django_celery_beat.models import PeriodicTask, IntervalSchedule
from django.utils import timezone


class Command(BaseCommand):
    help = 'Cria as tasks periódicas iniciais do Celery Beat'

    def add_arguments(self, parser):
        parser.add_argument(
            '--update',
            action='store_true',
            help='Atualiza tasks existentes ao invés de apenas criar novas',
        )
        parser.add_argument(
            '--interval-verificacao',
            type=int,
            default=5,
            help='Intervalo em minutos para verificar streamings (padrão: 5)',
        )
        parser.add_argument(
            '--interval-cameras',
            type=int,
            default=60,
            help='Intervalo em minutos para sincronizar câmeras (padrão: 60)',
        )
        parser.add_argument(
            '--interval-clientes',
            type=int,
            default=60,
            help='Intervalo em minutos para sincronizar clientes (padrão: 60)',
        )
<<<<<<< HEAD
        parser.add_argument(
            '--interval-timeout-iniciando',
            type=int,
            default=30,
            help='Intervalo em segundos para verificar streams presos em INICIANDO (padrão: 30)',
        )
        parser.add_argument(
            '--interval-retry-erro',
            type=int,
            default=10,
            help='Intervalo em segundos para tentar reiniciar streams com erro (padrão: 10)',
        )
=======
>>>>>>> parent of 5fd7013 (Enhance HLS streaming support and error handling)

    def handle(self, *args, **options):
        update = options['update']
        interval_verificacao = options['interval_verificacao']
        interval_cameras = options['interval_cameras']
        interval_clientes = options['interval_clientes']
<<<<<<< HEAD
        interval_timeout_iniciando = options['interval_timeout_iniciando']
        interval_retry_erro = options['interval_retry_erro']

        self.stdout.write(self.style.SUCCESS('Criando tasks periódicas iniciais...'))

        # 1. Task: verificar_streams_iniciando (alta frequência para detectar timeouts rapidamente)
        self._criar_task_periodica(
            name='Verificar Streams Presos em INICIANDO',
            task='straming.verificar_streams_iniciando',
            interval_seconds=interval_timeout_iniciando,
            description='Verifica streams presos em status INICIANDO há mais de 60 segundos e tenta reiniciar',
            enabled=True,
            update=update,
            use_seconds=True
        )

        # 2. Task: reiniciar_streamings_com_erro (tentativa rápida de recuperação)
        self._criar_task_periodica(
            name='Reiniciar Streamings com Erro',
            task='straming.reiniciar_streamings_com_erro',
            interval_seconds=interval_retry_erro,
            description='Tenta reiniciar streamings que falharam (status ERRO) a cada 10 segundos',
            enabled=True,
            update=update,
            use_seconds=True
        )

        # 3. Task: verificar_e_manter_streamings
=======

        self.stdout.write(self.style.SUCCESS('Criando tasks periódicas iniciais...'))

        # 1. Task: verificar_e_manter_streamings
>>>>>>> parent of 5fd7013 (Enhance HLS streaming support and error handling)
        self._criar_task_periodica(
            name='Verificar e Manter Streamings',
            task='straming.verificar_e_manter_streamings',
            interval_minutes=interval_verificacao,
            description='Verifica todas as câmeras ativas e garante que seus streamings estejam rodando',
            enabled=True,
            update=update
        )

<<<<<<< HEAD
        # 4. Task: sincronizar_cameras_hikvision
=======
        # 2. Task: sincronizar_cameras_hikvision
>>>>>>> parent of 5fd7013 (Enhance HLS streaming support and error handling)
        self._criar_task_periodica(
            name='Sincronizar Câmeras Hikvision',
            task='cameras.sincronizar_cameras_hikvision',
            interval_minutes=interval_cameras,
            description='Sincroniza todas as câmeras da Hikvision',
            enabled=True,
            update=update
        )

<<<<<<< HEAD
        # 5. Task: sincronizar_clientes_hikvision
=======
        # 3. Task: sincronizar_clientes_hikvision
>>>>>>> parent of 5fd7013 (Enhance HLS streaming support and error handling)
        self._criar_task_periodica(
            name='Sincronizar Clientes Hikvision',
            task='clientes.sincronizar_clientes_hikvision',
            interval_minutes=interval_clientes,
            description='Sincroniza todos os clientes da Hikvision',
            enabled=True,
            update=update
        )

        self.stdout.write(self.style.SUCCESS('\n✓ Tasks periódicas criadas/atualizadas com sucesso!'))
        self.stdout.write(self.style.WARNING('\nLembre-se de iniciar o Celery Beat para executar as tasks:'))
        self.stdout.write(self.style.WARNING('  celery -A config beat --loglevel=info'))

    def _criar_task_periodica(self, name, task, interval_minutes, description, enabled=True, update=False):
        """
        Cria ou atualiza uma task periódica.
        
        Args:
            name: Nome da task periódica
            task: Nome completo da task (ex: 'straming.verificar_e_manter_streamings')
            interval_minutes: Intervalo em minutos
            description: Descrição da task
            enabled: Se a task deve estar habilitada
            update: Se deve atualizar task existente
        """
        try:
            # Obter ou criar o intervalo
            schedule, created = IntervalSchedule.objects.get_or_create(
                every=interval_minutes,
                period=IntervalSchedule.MINUTES,
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ Criado intervalo: {interval_minutes} minutos')
                )

            # Verificar se a task já existe
            try:
                periodic_task = PeriodicTask.objects.get(name=name)
                
                if update:
                    # Atualizar task existente
                    periodic_task.task = task
                    periodic_task.interval = schedule
                    periodic_task.enabled = enabled
                    periodic_task.description = description
                    periodic_task.save()
                    self.stdout.write(
                        self.style.SUCCESS(f'  ✓ Atualizada: {name} (a cada {interval_minutes} minutos)')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(f'  - Já existe: {name} (use --update para atualizar)')
                    )
            except PeriodicTask.DoesNotExist:
                # Criar nova task
                periodic_task = PeriodicTask.objects.create(
                    name=name,
                    task=task,
                    interval=schedule,
                    enabled=enabled,
                    description=description,
                    start_time=timezone.now(),
                )
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ Criada: {name} (a cada {interval_minutes} minutos)')
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ✗ Erro ao criar/atualizar {name}: {str(e)}')
            )
            raise

