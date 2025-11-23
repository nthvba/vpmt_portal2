from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from .models import WorkCategory, WorkProgram, WorkTask, TaskResult
from core.models import Department

User = get_user_model()


class WorkCategoryModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_create_category(self):
        """Test creating a work category"""
        category = WorkCategory.objects.create(
            code='I',
            name='Test Category',
            created_by=self.user
        )
        self.assertEqual(category.level, 1)
        self.assertTrue(category.is_active)
    
    def test_category_hierarchy(self):
        """Test category parent-child relationship"""
        parent = WorkCategory.objects.create(
            code='I',
            name='Parent Category',
            created_by=self.user
        )
        child = WorkCategory.objects.create(
            code='I.1',
            name='Child Category',
            parent=parent,
            created_by=self.user
        )
        self.assertEqual(child.level, 2)
        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())


class WorkProgramModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.department = Department.objects.create(
            name='Test Department',
            code='TD'
        )
    
    def test_create_program(self):
        """Test creating a work program"""
        program = WorkProgram.objects.create(
            code='CT-TEST-001',
            name='Test Program',
            department=self.department,
            period_type='month',
            year=2024,
            month=1,
            created_by=self.user
        )
        self.assertEqual(program.status, 'draft')
        self.assertEqual(str(program), 'CT-TEST-001 - Test Program')
    
    def test_program_approval(self):
        """Test program approval process"""
        program = WorkProgram.objects.create(
            code='CT-TEST-002',
            name='Test Program 2',
            department=self.department,
            period_type='year',
            year=2024,
            status='pending',
            created_by=self.user
        )
        
        # Approve program
        program.status = 'approved'
        program.approved_by = self.user
        program.approved_at = timezone.now()
        program.save()
        
        self.assertEqual(program.status, 'approved')
        self.assertIsNotNone(program.approved_at)


class WorkTaskModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.department = Department.objects.create(
            name='Test Department',
            code='TD'
        )
        self.category = WorkCategory.objects.create(
            code='I',
            name='Test Category',
            created_by=self.user
        )
        self.program = WorkProgram.objects.create(
            code='CT-TEST-001',
            name='Test Program',
            department=self.department,
            period_type='month',
            year=2024,
            month=1,
            created_by=self.user
        )
    
    def test_create_task(self):
        """Test creating a work task"""
        deadline = timezone.now().date() + timedelta(days=30)
        task = WorkTask.objects.create(
            work_program=self.program,
            work_category=self.category,
            content='Test Task Content',
            assignee=self.user,
            deadline=deadline,
            created_by=self.user
        )
        self.assertEqual(task.work_program, self.program)
        self.assertFalse(task.is_overdue())
    
    def test_overdue_task(self):
        """Test overdue task detection"""
        deadline = timezone.now().date() - timedelta(days=1)
        task = WorkTask.objects.create(
            work_program=self.program,
            work_category=self.category,
            content='Overdue Task',
            assignee=self.user,
            deadline=deadline,
            created_by=self.user
        )
        self.assertTrue(task.is_overdue())


class WorkProgramViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.department = Department.objects.create(
            name='Test Department',
            code='TD'
        )
        self.client.login(username='testuser', password='testpass123')
    
    def test_program_list_view(self):
        """Test program list view"""
        response = self.client.get(reverse('wp:program_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'wp/programs/list.html')
    
    def test_program_create_view(self):
        """Test program create view"""
        response = self.client.get(reverse('wp:program_create'))
        self.assertEqual(response.status_code, 200)
        
        # Test POST
        data = {
            'code': 'CT-TEST-003',
            'name': 'New Test Program',
            'department': self.department.id,
            'period_type': 'month',
            'year': 2024,
            'month': 6,
        }
        response = self.client.post(reverse('wp:program_create'), data)
        self.assertEqual(WorkProgram.objects.count(), 1)
