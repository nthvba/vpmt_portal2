from django import forms
from django.core.exceptions import ValidationError
from .models import (
    WorkCategory, WorkProgram, WorkTask, TaskResult,
    ExtraProgramTask, ExtraTaskResult
)


class WorkCategoryForm(forms.ModelForm):
    """Form danh mục công việc"""
    
    class Meta:
        model = WorkCategory
        fields = ['code', 'name', 'parent', 'description', 'order', 'is_active']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mã công việc'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tên công việc'}),
            'parent': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'value': 0}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Chỉ cho phép chọn danh mục cấp 1 và 2 làm parent
        if self.instance.pk:
            self.fields['parent'].queryset = WorkCategory.objects.filter(
                level__lt=3, is_active=True
            ).exclude(pk=self.instance.pk)
        else:
            self.fields['parent'].queryset = WorkCategory.objects.filter(
                level__lt=3, is_active=True
            )
    
    def clean(self):
        cleaned_data = super().clean()
        parent = cleaned_data.get('parent')
        
        if parent and parent.level >= 3:
            raise ValidationError('Chỉ có thể chọn danh mục cấp 1 hoặc 2 làm danh mục cha')
        
        return cleaned_data


class WorkProgramForm(forms.ModelForm):
    """Form chương trình công tác"""
    
    class Meta:
        model = WorkProgram
        fields = [
            'code', 'name', 'department', 'period_type',
            'year', 'month', 'quarter', 'description'
        ]
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mã chương trình'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tên chương trình'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'period_type': forms.Select(attrs={'class': 'form-control', 'id': 'id_period_type'}),
            'year': forms.NumberInput(attrs={'class': 'form-control'}),
            'month': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_month'}),
            'quarter': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_quarter'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        period_type = cleaned_data.get('period_type')
        month = cleaned_data.get('month')
        quarter = cleaned_data.get('quarter')
        
        if period_type == 'month' and not month:
            raise ValidationError('Vui lòng chọn tháng')
        
        if period_type == 'quarter' and not quarter:
            raise ValidationError('Vui lòng chọn quý')
        
        return cleaned_data


class WorkTaskForm(forms.ModelForm):
    """Form công việc"""
    
    class Meta:
        model = WorkTask
        fields = [
            'work_category', 'content', 'director',
            'assignee', 'deadline', 'order', 'notes'
        ]
        widgets = {
            'work_category': forms.Select(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'director': forms.Select(attrs={'class': 'form-control'}),
            'assignee': forms.Select(attrs={'class': 'form-control'}),
            'deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'value': 0}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class TaskResultForm(forms.ModelForm):
    """Form kết quả thực hiện"""
    
    class Meta:
        model = TaskResult
        fields = [
            'content', 'completion_status', 'completion_date',
            'executor', 'coordinators', 'attachments', 'notes'
        ]
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'completion_status': forms.Select(attrs={'class': 'form-control'}),
            'completion_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'executor': forms.Select(attrs={'class': 'form-control'}),
            'coordinators': forms.SelectMultiple(attrs={'class': 'form-control', 'size': 5}),
            'attachments': forms.FileInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ExtraProgramTaskForm(forms.ModelForm):
    """Form công việc ngoài chương trình"""
    
    class Meta:
        model = ExtraProgramTask
        fields = [
            'department', 'work_category', 'year', 'month', 'quarter',
            'content', 'director', 'assignee', 'completion_date', 'notes'
        ]
        widgets = {
            'department': forms.Select(attrs={'class': 'form-control'}),
            'work_category': forms.Select(attrs={'class': 'form-control'}),
            'year': forms.NumberInput(attrs={'class': 'form-control'}),
            'month': forms.NumberInput(attrs={'class': 'form-control'}),
            'quarter': forms.NumberInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'director': forms.Select(attrs={'class': 'form-control'}),
            'assignee': forms.Select(attrs={'class': 'form-control'}),
            'completion_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ExtraTaskResultForm(forms.ModelForm):
    """Form kết quả ngoài chương trình"""
    
    class Meta:
        model = ExtraTaskResult
        fields = [
            'content', 'completion_status', 'completion_date',
            'executor', 'coordinators', 'attachments', 'notes'
        ]
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'completion_status': forms.Select(attrs={'class': 'form-control'}),
            'completion_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'executor': forms.Select(attrs={'class': 'form-control'}),
            'coordinators': forms.SelectMultiple(attrs={'class': 'form-control', 'size': 5}),
            'attachments': forms.FileInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class WorkProgramFilterForm(forms.Form):
    """Form lọc chương trình công tác"""
    department = forms.ModelChoiceField(
        queryset=None,
        required=False,
        empty_label='Tất cả phòng ban',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    period_type = forms.ChoiceField(
        choices=[('', 'Tất cả')] + WorkProgram.PERIOD_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    year = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Năm'})
    )
    status = forms.ChoiceField(
        choices=[('', 'Tất cả')] + WorkProgram.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        from apps.hr.models import Department
        super().__init__(*args, **kwargs)
        self.fields['department'].queryset = Department.objects.filter(is_active=True)


