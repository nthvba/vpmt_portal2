# hr/management/commands/init_leave_balance.py
from django.core.management.base import BaseCommand
from hr.models import Employee, LeaveBalance
from datetime import datetime

class Command(BaseCommand):
    help = 'Khởi tạo số dư phép cho tất cả nhân viên'

    def add_arguments(self, parser):
        parser.add_argument(
            '--year',
            type=int,
            default=datetime.now().year,
            help='Năm cần khởi tạo (mặc định: năm hiện tại)'
        )

    def handle(self, *args, **options):
        year = options['year']
        
        employees = Employee.objects.filter(status='active')
        created_count = 0
        updated_count = 0
        
        for employee in employees:
            leave_balance, created = LeaveBalance.objects.get_or_create(
                employee=employee,
                year=year,
                defaults={
                    'total_days': 12,  # Mặc định 12 ngày phép/năm
                    'used_days': 0,
                    'remaining_days': 12,
                    'carried_over': 0
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Đã tạo số dư phép cho {employee.get_full_name()}')
                )
            else:
                # Cập nhật số ngày đã sử dụng
                leave_balance.update_used_days()
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Đã cập nhật số dư phép cho {employee.get_full_name()}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nHoàn thành! Đã tạo {created_count} và cập nhật {updated_count} bản ghi.'
            )
        )
