from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
from ..models import Employee, Department, Position, LeaveType, LeaveRequest
from .serializers import (
    EmployeeSerializer, DepartmentSerializer, PositionSerializer,
    LeaveTypeSerializer, LeaveRequestSerializer
)


class EmployeeListAPI(generics.ListAPIView):
    """API list employees with search"""
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Employee.objects.select_related('department', 'position', 'user')
        search = self.request.query_params.get('search', None)
        
        if search:
            queryset = queryset.filter(
                Q(employee_code__icontains=search) |
                Q(full_name__icontains=search) |
                Q(phone__icontains=search) |
                Q(personal_email__icontains=search)
            )
        
        return queryset


class EmployeeDetailAPI(generics.RetrieveAPIView):
    """API get employee detail"""
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]


class EmployeeLeaveInfoAPI(APIView):
    """API get employee leave information"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            employee = Employee.objects.get(pk=pk)
            data = {
                'total_leave': employee.annual_leave_days,
                'used_leave': employee.get_used_leave_days(),
                'remaining_leave': employee.get_remaining_leave_days(),
                'leave_by_type': employee.get_leave_by_type()
            }
            return Response(data)
        except Employee.DoesNotExist:
            return Response({'error': 'Employee not found'}, status=status.HTTP_404_NOT_FOUND)


class BirthdaysThisMonthAPI(APIView):
    """API get employees with birthdays this month"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        today = timezone.now().date()
        employees = Employee.objects.filter(
            date_of_birth__month=today.month,
            is_active=True
        ).values('id', 'full_name', 'date_of_birth', 'department__name')
        
        return Response(list(employees))


class LeaveTypeListAPI(generics.ListAPIView):
    """API list leave types"""
    queryset = LeaveType.objects.filter(is_active=True)
    serializer_class = LeaveTypeSerializer
    permission_classes = [IsAuthenticated]


class LeaveTypeDetailAPI(generics.RetrieveAPIView):
    """API get leave type detail"""
    queryset = LeaveType.objects.all()
    serializer_class = LeaveTypeSerializer
    permission_classes = [IsAuthenticated]


class LeaveRequestListAPI(generics.ListAPIView):
    """API list leave requests"""
    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = LeaveRequest.objects.select_related(
            'employee', 'leave_type', 'approved_by'
        )
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by employee
        employee_id = self.request.query_params.get('employee', None)
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if start_date:
            queryset = queryset.filter(start_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(end_date__lte=end_date)
        
        return queryset.order_by('-created_at')


class LeaveRequestDetailAPI(generics.RetrieveAPIView):
    """API get leave request detail"""
    queryset = LeaveRequest.objects.all()
    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated]


class DepartmentListAPI(generics.ListAPIView):
    """API list departments"""
    queryset = Department.objects.filter(is_active=True).annotate(
        employee_count=Count('employees')
    )
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]


class DepartmentDetailAPI(generics.RetrieveAPIView):
    """API get department detail"""
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]


class PositionListAPI(generics.ListAPIView):
    """API list positions"""
    queryset = Position.objects.filter(is_active=True)
    serializer_class = PositionSerializer
    permission_classes = [IsAuthenticated]


class GenerateEmployeeCodeAPI(APIView):
    """API generate employee code"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Generate code format: EMP + Year + Sequential number
        year = timezone.now().year
        prefix = f"EMP{year}"
        
        # Get last employee code
        last_employee = Employee.objects.filter(
            employee_code__startswith=prefix
        ).order_by('-employee_code').first()
        
        if last_employee:
            last_number = int(last_employee.employee_code[-4:])
            new_number = last_number + 1
        else:
            new_number = 1
        
        new_code = f"{prefix}{new_number:04d}"
        
        return Response({'code': new_code})


class BulkDeleteAPI(APIView):
    """API bulk delete records"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        ids = request.data.get('ids', [])
        model_name = request.data.get('model', None)
        
        if not ids or not model_name:
            return Response(
                {'error': 'Missing required parameters'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            if model_name == 'employee':
                Employee.objects.filter(id__in=ids).delete()
            elif model_name == 'department':
                Department.objects.filter(id__in=ids).delete()
            elif model_name == 'position':
                Position.objects.filter(id__in=ids).delete()
            elif model_name == 'leave_request':
                LeaveRequest.objects.filter(id__in=ids).delete()
            else:
                return Response(
                    {'error': 'Invalid model name'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            return Response({'message': 'Deleted successfully'})
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
