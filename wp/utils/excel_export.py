from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from django.http import HttpResponse
from django.utils import timezone
from datetime import datetime


class ExcelExporter:
    """Base class for Excel export functionality"""
    
    def __init__(self):
        self.workbook = Workbook()
        self.worksheet = self.workbook.active
        self.row = 1
        
        # Define styles
        self.header_font = Font(name='Arial', size=12, bold=True, color='FFFFFF')
        self.header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        self.header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        
        self.title_font = Font(name='Arial', size=14, bold=True)
        self.title_alignment = Alignment(horizontal='center', vertical='center')
        
        self.normal_font = Font(name='Arial', size=11)
        self.normal_alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
        
        self.border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
    
    def set_column_widths(self, widths):
        """Set column widths"""
        for i, width in enumerate(widths, start=1):
            self.worksheet.column_dimensions[get_column_letter(i)].width = width
    
    def write_title(self, title, colspan=1):
        """Write title row"""
        cell = self.worksheet.cell(row=self.row, column=1, value=title)
        cell.font = self.title_font
        cell.alignment = self.title_alignment
        
        if colspan > 1:
            self.worksheet.merge_cells(
                start_row=self.row,
                start_column=1,
                end_row=self.row,
                end_column=colspan
            )
        
        self.row += 1
    
    def write_info_row(self, label, value, colspan=1):
        """Write information row"""
        cell = self.worksheet.cell(row=self.row, column=1, value=label)
        cell.font = Font(name='Arial', size=11, bold=True)
        
        value_cell = self.worksheet.cell(row=self.row, column=2, value=value)
        value_cell.font = self.normal_font
        
        if colspan > 2:
            self.worksheet.merge_cells(
                start_row=self.row,
                start_column=2,
                end_row=self.row,
                end_column=colspan
            )
        
        self.row += 1
    
    def write_header_row(self, headers):
        """Write header row"""
        for col, header in enumerate(headers, start=1):
            cell = self.worksheet.cell(row=self.row, column=col, value=header)
            cell.font = self.header_font
            cell.fill = self.header_fill
            cell.alignment = self.header_alignment
            cell.border = self.border
        
        self.row += 1
    
    def write_data_row(self, data):
        """Write data row"""
        for col, value in enumerate(data, start=1):
            cell = self.worksheet.cell(row=self.row, column=col, value=value)
            cell.font = self.normal_font
            cell.alignment = self.normal_alignment
            cell.border = self.border
        
        self.row += 1
    
    def get_response(self, filename):
        """Get HTTP response with Excel file"""
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        self.workbook.save(response)
        return response


class ProgramExporter(ExcelExporter):
    """Export work program to Excel"""
    
    def export_program_detail(self, program):
        """Export program detail with tasks"""
        # Title
        self.write_title(f'CHƯƠNG TRÌNH CÔNG TÁC', colspan=8)
        self.write_title(f'{program.name}', colspan=8)
        self.row += 1
        
        # Program info
        self.write_info_row('Mã chương trình:', program.code, colspan=8)
        self.write_info_row('Phòng ban:', program.department.name, colspan=8)
        
        period_text = ''
        if program.period_type == 'month':
            period_text = f'Tháng {program.month}/{program.year}'
        elif program.period_type == 'quarter':
            period_text = f'Quý {program.quarter}/{program.year}'
        else:
            period_text = f'Năm {program.year}'
        
        self.write_info_row('Kỳ:', period_text, colspan=8)
        self.write_info_row('Trạng thái:', program.get_status_display(), colspan=8)
        self.row += 1
        
        # Tasks header
        headers = [
            'STT',
            'Danh mục công việc',
            'Nội dung công việc',
            'Người chỉ đạo',
            'Người thực hiện',
            'Thời gian hoàn thành',
            'Ghi chú',
            'Kết quả'
        ]
        self.write_header_row(headers)
        
        # Set column widths
        self.set_column_widths([5, 20, 35, 20, 20, 15, 20, 25])
        
        # Tasks data
        tasks = program.tasks.select_related(
            'work_category', 'director', 'assignee'
        ).prefetch_related('results').order_by('order', 'id')
        
        for idx, task in enumerate(tasks, start=1):
            director_name = task.director.full_name if task.director else ''
            assignee_name = task.assignee.full_name if task.assignee else ''
            
            # Get latest result
            latest_result = task.results.order_by('-created_at').first()
            result_text = ''
            if latest_result:
                result_text = f"{latest_result.get_completion_status_display()}: {latest_result.content[:50]}"
            
            data = [
                idx,
                f"{task.work_category.code} - {task.work_category.name}",
                task.content,
                director_name,
                assignee_name,
                task.deadline.strftime('%d/%m/%Y'),
                task.notes or '',
                result_text
            ]
            self.write_data_row(data)
        
        # Footer
        self.row += 2
        current_date = timezone.now().strftime('%d/%m/%Y')
        self.write_info_row('Ngày xuất:', current_date, colspan=8)
        
        filename = f"CT_{program.code}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return self.get_response(filename)


class DepartmentReportExporter(ExcelExporter):
    """Export department report to Excel"""
    
    def export_report(self, department_stats, filters):
        """Export department statistics report"""
        # Title
        self.write_title('BÁO CÁO THỐNG KÊ THEO PHÒNG BAN', colspan=8)
        self.row += 1
        
        # Filters info
        if filters.get('year'):
            self.write_info_row('Năm:', filters['year'], colspan=8)
        if filters.get('department'):
            self.write_info_row('Phòng ban:', filters['department'], colspan=8)
        if filters.get('period_type'):
            self.write_info_row('Loại kỳ:', filters['period_type'], colspan=8)
        self.row += 1
        
        # Header
        headers = [
            'STT',
            'Phòng ban',
            'Số chương trình',
            'Tổng công việc',
            'Đã hoàn thành',
            'Đang thực hiện',
            'Quá hạn',
            'Tỷ lệ hoàn thành (%)'
        ]
        self.write_header_row(headers)
        
        # Set column widths
        self.set_column_widths([5, 30, 15, 15, 15, 15, 15, 20])
        
        # Data
        for idx, stat in enumerate(department_stats, start=1):
            data = [
                idx,
                stat['department_name'],
                stat['total_programs'],
                stat['total_tasks'],
                stat['completed_tasks'],
                stat['in_progress_tasks'],
                stat['overdue_tasks'],
                stat['completion_rate']
            ]
            self.write_data_row(data)
        
        # Footer
        self.row += 2
        current_date = timezone.now().strftime('%d/%m/%Y %H:%M')
        self.write_info_row('Ngày xuất:', current_date, colspan=8)
        
        filename = f"BaoCao_PhongBan_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return self.get_response(filename)


class PeriodReportExporter(ExcelExporter):
    """Export period report to Excel"""
    
    def export_report(self, programs, period_stats, filters):
        """Export period statistics report"""
        # Title
        self.write_title('BÁO CÁO THỐNG KÊ THEO KỲ', colspan=9)
        self.row += 1
        
        # Filters info
        if filters.get('year'):
            self.write_info_row('Năm:', filters['year'], colspan=9)
        if filters.get('period_type'):
            self.write_info_row('Loại kỳ:', filters.get('period_type_display', filters['period_type']), colspan=9)
        self.row += 1
        
        # Header
        headers = [
            'STT',
            'Mã CT',
            'Tên chương trình',
            'Phòng ban',
            'Kỳ',
            'Số công việc',
            'Đã hoàn thành',
            'Tỷ lệ hoàn thành (%)',
            'Trạng thái'
        ]
        self.write_header_row(headers)
        
        # Set column widths
        self.set_column_widths([5, 15, 35, 20, 15, 12, 15, 18, 15])
        
        # Data
        for idx, program in enumerate(programs, start=1):
            period_text = ''
            if program.period_type == 'month':
                period_text = f'Tháng {program.month}/{program.year}'
            elif program.period_type == 'quarter':
                period_text = f'Quý {program.quarter}/{program.year}'
            else:
                period_text = f'Năm {program.year}'
            
            total_tasks = program.get_total_tasks()
            completed_tasks = program.get_completed_tasks()
            completion_rate = program.get_completion_rate()
            
            data = [
                idx,
                program.code,
                program.name,
                program.department.name,
                period_text,
                total_tasks,
                completed_tasks,
                completion_rate,
                program.get_status_display()
            ]
            self.write_data_row(data)
        
        # Summary statistics
        if period_stats:
            self.row += 2
            self.write_title('THỐNG KÊ TỔNG HỢP', colspan=9)
            
            summary_headers = ['Kỳ', 'Số CT', 'Tổng CV', 'Hoàn thành', 'Đang thực hiện', 'Quá hạn', 'Tỷ lệ (%)']
            self.write_header_row(summary_headers + ['', ''])
            
            for stat in period_stats:
                period_text = ''
                if stat['period_type'] == 'month':
                    period_text = f"Tháng {stat['month']}/{stat['year']}"
                elif stat['period_type'] == 'quarter':
                    period_text = f"Quý {stat['quarter']}/{stat['year']}"
                else:
                    period_text = f"Năm {stat['year']}"
                
                summary_data = [
                    period_text,
                    stat['total_programs'],
                    stat['total_tasks'],
                    stat['completed_tasks'],
                    stat['in_progress_tasks'],
                    stat['overdue_tasks'],
                    stat['completion_rate'],
                    '',
                    ''
                ]
                self.write_data_row(summary_data)
        
        # Footer
        self.row += 2
        current_date = timezone.now().strftime('%d/%m/%Y %H:%M')
        self.write_info_row('Ngày xuất:', current_date, colspan=9)
        
        filename = f"BaoCao_TheoKy_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return self.get_response(filename)


class SummaryReportExporter(ExcelExporter):
    """Export summary report to Excel"""
    
    def export_report(self, data):
        """Export comprehensive summary report"""
        # Title
        self.write_title('BÁO CÁO TỔNG HỢP CHƯƠNG TRÌNH CÔNG TÁC', colspan=10)
        self.row += 1
        
        # Overall statistics
        self.write_info_row('Tổng số chương trình:', data['total_programs'], colspan=10)
        self.write_info_row('Tổng số công việc:', data['total_tasks'], colspan=10)
        self.write_info_row('Đã hoàn thành:', data['completed_tasks'], colspan=10)
        self.write_info_row('Tỷ lệ hoàn thành:', f"{data['completion_rate']}%", colspan=10)
        self.row += 2
        
        # Department statistics
        self.write_title('THỐNG KÊ THEO PHÒNG BAN', colspan=10)
        
        dept_headers = [
            'STT', 'Phòng ban', 'Số CT', 'Tổng CV', 
            'Hoàn thành', 'Đang thực hiện', 'Quá hạn', 
            'Chưa bắt đầu', 'Tỷ lệ (%)', 'Xếp hạng'
        ]
        self.write_header_row(dept_headers)
        self.set_column_widths([5, 25, 10, 10, 12, 12, 10, 12, 12, 12])
        
        for idx, dept in enumerate(data.get('department_stats', []), start=1):
            dept_data = [
                idx,
                dept['department_name'],
                dept['total_programs'],
                dept['total_tasks'],
                dept['completed_tasks'],
                dept['in_progress_tasks'],
                dept['overdue_tasks'],
                dept.get('not_started_tasks', 0),
                dept['completion_rate'],
                self._get_ranking(dept['completion_rate'])
            ]
            self.write_data_row(dept_data)
        
        # Category statistics
        self.row += 2
        self.write_title('THỐNG KÊ THEO DANH MỤC CÔNG VIỆC', colspan=10)
        
        cat_headers = [
            'STT', 'Danh mục', 'Tổng CV', 'Hoàn thành', 
            'Đang thực hiện', 'Quá hạn', 'Tỷ lệ (%)', '', '', ''
        ]
        self.write_header_row(cat_headers)
        
        for idx, cat in enumerate(data.get('category_stats', []), start=1):
            cat_data = [
                idx,
                cat['name'],
                cat['total'],
                cat['completed'],
                cat.get('in_progress', 0),
                cat.get('overdue', 0),
                cat['rate'],
                '', '', ''
            ]
            self.write_data_row(cat_data)
        
        # Footer
        self.row += 2
        current_date = timezone.now().strftime('%d/%m/%Y %H:%M')
        self.write_info_row('Ngày xuất:', current_date, colspan=10)
        
        filename = f"BaoCao_TongHop_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return self.get_response(filename)
    
    def _get_ranking(self, rate):
        """Get ranking based on completion rate"""
        if rate >= 90:
            return 'Xuất sắc'
        elif rate >= 80:
            return 'Tốt'
        elif rate >= 70:
            return 'Khá'
        elif rate >= 50:
            return 'Trung bình'
        else:
            return 'Cần cải thiện'
