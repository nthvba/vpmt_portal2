// HR Module JavaScript

$(document).ready(function() {
    // Initialize tooltips
    $('[data-toggle="tooltip"]').tooltip();
    
    // Initialize popovers
    $('[data-toggle="popover"]').popover();
    
    // Confirm delete
    $('.btn-delete').on('click', function(e) {
        if (!confirm('Bạn có chắc chắn muốn xóa?')) {
            e.preventDefault();
        }
    });
    
    // Auto-hide alerts
    setTimeout(function() {
        $('.alert-dismissible').fadeOut('slow');
    }, 5000);
    
    // Employee search with autocomplete
    $('#employee-search').autocomplete({
        source: function(request, response) {
            $.ajax({
                url: '/hr/api/employees/',
                data: {
                    search: request.term
                },
                success: function(data) {
                    response($.map(data.results, function(item) {
                        return {
                            label: item.employee_code + ' - ' + item.full_name,
                            value: item.full_name,
                            id: item.id
                        };
                    }));
                }
            });
        },
        minLength: 2,
        select: function(event, ui) {
            window.location.href = '/hr/employees/' + ui.item.id + '/';
        }
    });
    
    // Department tree toggle
    $('.department-tree-toggle').on('click', function() {
        $(this).next('.department-tree-children').slideToggle();
        $(this).find('i').toggleClass('fa-chevron-down fa-chevron-right');
    });
    
    // Leave request date validation
    $('#id_start_date, #id_end_date').on('change', function() {
        var startDate = new Date($('#id_start_date').val());
        var endDate = new Date($('#id_end_date').val());
        
        if (endDate < startDate) {
            alert('Ngày kết thúc phải sau ngày bắt đầu!');
            $('#id_end_date').val('');
        }
    });
    
    // Calculate leave days
    function calculateLeaveDays() {
        var startDate = new Date($('#id_start_date').val());
        var endDate = new Date($('#id_end_date').val());
        
        if (startDate && endDate && endDate >= startDate) {
            var timeDiff = Math.abs(endDate.getTime() - startDate.getTime());
            var diffDays = Math.ceil(timeDiff / (1000 * 3600 * 24)) + 1;
            
            $('#leave-days-display').text(diffDays + ' ngày');
        }
    }
    
    $('#id_start_date, #id_end_date').on('change', calculateLeaveDays);
    
    // Avatar preview
    $('#id_avatar').on('change', function() {
        var file = this.files[0];
        if (file) {
            var reader = new FileReader();
            reader.onload = function(e) {
                $('#avatar-preview').attr('src', e.target.result).show();
            };
            reader.readAsDataURL(file);
        }
    });
    
    // Copy to current address
    $('#copy-to-current').on('click', function() {
        var permanentAddress = $('#id_permanent_address').val();
        $('#id_current_address').val(permanentAddress);
    });
    
    // Export to Excel
    $('.btn-export-excel').on('click', function() {
        var url = $(this).data('url');
        var params = window.location.search;
        window.location.href = url + params;
    });
    
    // Print
    $('.btn-print').on('click', function() {
        window.print();
    });
    
    // DataTables initialization
    if ($('.data-table').length) {
        $('.data-table').DataTable({
            language: {
                url: '//cdn.datatables.net/plug-ins/1.11.5/i18n/vi.json'
            },
            pageLength: 25,
            responsive: true,
            order: [[0, 'asc']]
        });
    }
    
    // Chart.js - Department Statistics
    if ($('#departmentChart').length) {
        var ctx = document.getElementById('departmentChart').getContext('2d');
        var departmentChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: departmentLabels,
                datasets: [{
                    label: 'Số nhân viên',
                    data: departmentData,
                    backgroundColor: 'rgba(78, 115, 223, 0.8)',
                    borderColor: 'rgba(78, 115, 223, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Chart.js - Leave Statistics
    if ($('#leaveChart').length) {
        var ctx = document.getElementById('leaveChart').getContext('2d');
        var leaveChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: leaveLabels,
                datasets: [{
                    data: leaveData,
                    backgroundColor: [
                        'rgba(78, 115, 223, 0.8)',
                        'rgba(28, 200, 138, 0.8)',
                        'rgba(54, 185, 204, 0.8)',
                        'rgba(246, 194, 62, 0.8)',
                        'rgba(231, 74, 59, 0.8)'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }
    
    // Select2 initialization
    if ($('.select2').length) {
        $('.select2').select2({
            theme: 'bootstrap-5',
            width: '100%'
        });
    }
    
    // Date range picker
    if ($('.daterange').length) {
        $('.daterange').daterangepicker({
            locale: {
                format: 'DD/MM/YYYY',
                separator: ' - ',
                applyLabel: 'Áp dụng',
                cancelLabel: 'Hủy',
                fromLabel: 'Từ',
                toLabel: 'Đến',
                customRangeLabel: 'Tùy chỉnh',
                weekLabel: 'T',
                daysOfWeek: ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'],
                monthNames: [
                    'Tháng 1', 'Tháng 2', 'Tháng 3', 'Tháng 4', 'Tháng 5', 'Tháng 6',
                    'Tháng 7', 'Tháng 8', 'Tháng 9', 'Tháng 10', 'Tháng 11', 'Tháng 12'
                ],
                firstDay: 1
            }
        });
    }
    
    // Birthday notification
    function checkBirthdays() {
        $.ajax({
            url: '/hr/api/employees/birthdays_this_month/',
            success: function(data) {
                if (data.length > 0) {
                    var message = 'Có ' + data.length + ' nhân viên có sinh nhật trong tháng này!';
                    showNotification('info', message);
                }
            }
        });
    }
    
    // Show notification
    function showNotification(type, message) {
        var alertClass = 'alert-' + type;
        var html = '<div class="alert ' + alertClass + ' alert-dismissible fade show" role="alert">' +
                   message +
                   '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>' +
                   '</div>';
        $('#notification-container').append(html);
        
        setTimeout(function() {
            $('.alert').fadeOut('slow', function() {
                $(this).remove();
            });
        }, 5000);
    }
    
    // Check birthdays on page load
    checkBirthdays();
    
    // Form validation
    $('form').on('submit', function(e) {
        var isValid = true;
        
        // Check required fields
        $(this).find('[required]').each(function() {
            if (!$(this).val()) {
                isValid = false;
                $(this).addClass('is-invalid');
            } else {
                $(this).removeClass('is-invalid');
            }
        });
        
        if (!isValid) {
            e.preventDefault();
            showNotification('danger', 'Vui lòng điền đầy đủ thông tin bắt buộc!');
        }
    });
    
    // Remove invalid class on input
    $('input, select, textarea').on('change', function() {
        $(this).removeClass('is-invalid');
    });
    
    // Toggle password visibility
    $('.toggle-password').on('click', function() {
        var input = $($(this).data('target'));
        var icon = $(this).find('i');
        
        if (input.attr('type') === 'password') {
            input.attr('type', 'text');
            icon.removeClass('fa-eye').addClass('fa-eye-slash');
        } else {
            input.attr('type', 'password');
            icon.removeClass('fa-eye-slash').addClass('fa-eye');
        }
    });
    
    // Auto-generate employee code
    $('#generate-employee-code').on('click', function() {
        $.ajax({
            url: '/hr/api/generate-employee-code/',
            success: function(data) {
                $('#id_employee_code').val(data.code);
            }
        });
    });
    
    // Filter table
    $('#table-filter').on('keyup', function() {
        var value = $(this).val().toLowerCase();
        $('#data-table tbody tr').filter(function() {
            $(this).toggle($(this).text().toLowerCase().indexOf(value) > -1);
        });
    });
    
    // Bulk actions
    $('#select-all').on('change', function() {
        $('.select-item').prop('checked', $(this).prop('checked'));
        updateBulkActions();
    });
    
    $('.select-item').on('change', function() {
        updateBulkActions();
    });
    
    function updateBulkActions() {
        var selectedCount = $('.select-item:checked').length;
        if (selectedCount > 0) {
            $('#bulk-actions').show();
            $('#selected-count').text(selectedCount);
        } else {
            $('#bulk-actions').hide();
        }
    }
    
    // Bulk delete
    $('#bulk-delete').on('click', function() {
        if (!confirm('Bạn có chắc chắn muốn xóa ' + $('.select-item:checked').length + ' mục đã chọn?')) {
            return;
        }
        
        var ids = [];
        $('.select-item:checked').each(function() {
            ids.push($(this).val());
        });
        
        $.ajax({
            url: '/hr/api/bulk-delete/',
            method: 'POST',
            data: {
                ids: ids,
                csrfmiddlewaretoken: $('[name=csrfmiddlewaretoken]').val()
            },
            success: function(data) {
                showNotification('success', 'Đã xóa thành công!');
                location.reload();
            },
            error: function() {
                showNotification('danger', 'Có lỗi xảy ra!');
            }
        });
    });
});
