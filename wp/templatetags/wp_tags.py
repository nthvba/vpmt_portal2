from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def get_status_badge(status):
    """Hiển thị badge trạng thái"""
    badges = {
        'draft': '<span class="badge bg-secondary">Nháp</span>',
        'pending': '<span class="badge bg-warning">Chờ phê duyệt</span>',
        'approved': '<span class="badge bg-success">Đã phê duyệt</span>',
        'rejected': '<span class="badge bg-danger">Từ chối</span>',
    }
    return mark_safe(badges.get(status, status))


@register.filter
def get_completion_badge(status):
    """Hiển thị badge mức độ hoàn thành"""
    badges = {
        'completed_on_time': '<span class="badge bg-success">Hoàn thành - Đúng hạn</span>',
        'completed_late': '<span class="badge bg-warning">Hoàn thành - Quá hạn</span>',
        'in_progress': '<span class="badge bg-info">Đang thực hiện</span>',
        'not_completed': '<span class="badge bg-danger">Chưa hoàn thành</span>',
    }
    return mark_safe(badges.get(status, status))


@register.filter
def get_level_badge(level):
    """Hiển thị badge cấp độ"""
    badges = {
        1: '<span class="badge bg-primary">Cấp 1</span>',
        2: '<span class="badge bg-info">Cấp 2</span>',
        3: '<span class="badge bg-secondary">Cấp 3</span>',
    }
    return mark_safe(badges.get(level, str(level)))


@register.simple_tag
def render_category_tree(category, level=0):
    """Render cây danh mục"""
    indent = '&nbsp;&nbsp;&nbsp;&nbsp;' * level
    html = f'<div class="category-item level-{level}">'
    html += f'{indent}<i class="fas fa-folder"></i> {category.code} - {category.name}'
    html += '</div>'
    
    for child in category.children.filter(is_active=True).order_by('order', 'code'):
        html += render_category_tree(child, level + 1)
    
    return mark_safe(html)


@register.filter
def percentage(value, total):
    """Tính phần trăm"""
    if not total or total == 0:
        return 0
    return round((value / total) * 100, 2)
