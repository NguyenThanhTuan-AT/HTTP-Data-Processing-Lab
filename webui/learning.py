"""Page composition for existing practice engines; no new API behavior."""
from django.shortcuts import render
from authentication.browser import page_access
from .views import dashboard_page

PAGES = {
 'practice': ('HTTP Playground', 'Soạn yêu cầu HTTP với dữ liệu giả riêng, rồi đọc phản hồi.'),
 'fuzzing': ('HTTP Fuzzing', 'Kiểm chứng khả năng từ chối dữ liệu sai bằng 6 ca cố định.'),
 'rate': ('Rate Limiting', 'Quan sát giới hạn 5 yêu cầu trong cửa sổ 60 giây cho mỗi User trên endpoint thực hành.'),
 'stored_xss': ('Stored XSS', 'Lưu marker trong phiên riêng rồi đọc lại để minh họa dữ liệu tồn tại qua nhiều yêu cầu.'),
 'reflected_xss': ('Reflected XSS', 'Quan sát dữ liệu được phản hồi ngay trong bài minh họa cô lập.'),
 'access': ('Xác thực và phân quyền', 'So sánh thiếu danh tính, JWT giả và quyền Admin trên endpoint thăm dò.'),
 'history': ('Lịch sử thực hành', 'Đọc và lọc tối đa 200 metadata gần nhất của chính bạn.'),
 'security_monitor': ('Giám sát bảo mật', 'Phân biệt sự kiện audit thực tế với kết quả kiểm thử chủ động.'),
}

def guide_page(request):
    return render(request, 'webui/guide.html', {'active_nav':'guide', 'page_title':'Hướng dẫn sử dụng'})

@page_access(staff=False)
def learning_page(request, topic='practice'):
    title, description = PAGES[topic]
    return render(request, 'webui/practice.html', {'active_nav':topic, 'topic':topic, 'page_title':title, 'description':description})

@page_access(staff=True)
def security_monitor_page(request):
    title, description = PAGES['security_monitor']
    return render(request, 'webui/practice.html', {'active_nav':'security_monitor', 'topic':'security_monitor', 'page_title':title, 'description':description})

@page_access(staff=True)
def request_logs_page(request):
    return render(request, 'webui/dashboard.html', {'active_nav':'request_logs', 'page_title':'Giám sát HTTP / Request Logs'})
