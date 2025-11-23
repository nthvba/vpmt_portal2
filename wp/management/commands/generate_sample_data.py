from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
import random
from wp.models import WorkCategory, WorkProgram, WorkTask, TaskResult
from core.models import Department

User = get_user_model()


class Command(BaseCommand):
    help = 'Generate sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Generating sample data...')
        
        # Get or create test user
        user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        
        # Get departments
        departments = list(Department.objects.all()[:5])
        if not departments:
            self.stdout.write(self.style.ERROR('No departments found. Please create departments first.'))
            return
        
        # Create categories if not exist
        if WorkCategory.objects.count() == 0:
            self.create_categories(user)
        
        categories = list(WorkCategory.objects.all())
        
        # Create programs
        for i in range(10):
            dept = random.choice(departments)
            period_type = random.choice(['month', 'quarter', 'year'])
            year = random.choice([2023, 2024, 2025])
            
            program_data = {
                'code': f'CT-TEST-{year}-{i+1:03d}',
                'name': f'Chương trình công tác số {i+1}',
                'department': dept,
                'period_type': period_type,
                'year': year,
                'status': random.choice(['draft', 'pending', 'approved']),
                'created_by': user
            }
            
            if period_type == 'month':
                program_data['month'] = random.randint(1, 12)
            elif period_type == 'quarter':
                program_data['quarter'] = random.randint(1, 4)
            
            program = WorkProgram.objects.create(**program_data)
            
            # Create tasks for program
            for j in range(random.randint(5, 15)):
                deadline = timezone.now().date() + timedelta(days=random.randint(1, 90))
                
                task = WorkTask.objects.create(
                    work_program=program,
                    work_category=random.choice(categories),
                    content=f'Công việc {j+1} của chương trình {program.code}',
                    director=user if random.choice([True, False]) else None,
                    assignee=user,
                    deadline=deadline,
                    order=j+1,
                    created_by=user
                )
                
                # Create some results
                if random.choice([True, False]):
                    TaskResult.objects.create(
                        work_task=task,
                        content=f'Kết quả thực hiện công việc {task.id}',
                        executor=user,
                        completion_date=deadline - timedelta(days=random.randint(1, 10)),
                        completion_status=random.choice(['completed', 'in_progress', 'pending']),
                        created_by=user
                    )
        
        self.stdout.write(self.style.SUCCESS('Successfully generated sample data'))
    
    def create_categories(self, user):
        """Create sample categories"""
        categories_data = [
            {'code': 'I', 'name': 'Công tác chính trị tư tưởng', 'parent': None},
            {'code': 'II', 'name': 'Công tác tổ chức cán bộ', 'parent': None},
            {'code': 'III', 'name': 'Công tác kiểm tra, giám sát', 'parent': None},
            {'code': 'IV', 'name': 'Công tác dân vận', 'parent': None},
            {'code': 'V', 'name': 'Công tác khác', 'parent': None},
        ]
        
        for data in categories_data:
            WorkCategory.objects.create(
                **data,
                order=0,
                is_active=True,
                created_by=user
            )
