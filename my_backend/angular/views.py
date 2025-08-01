from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Student
from .serializers import StudentSerializer
from django.http import HttpResponse, JsonResponse
import csv
import json
from rest_framework.decorators import action
from datetime import datetime
from decimal import Decimal, InvalidOperation
from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
import re


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all().order_by('-studentid')
    serializer_class = StudentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        students = Student.objects.all().order_by('-studentid')
        serialized_students = StudentSerializer(students, many=True)
        return Response(serialized_students.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='export/csv')
    def export_students_csv(self, request):
        students = Student.objects.all()
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="students.csv"'
        writer = csv.writer(response)
        writer.writerow(['NRC', 'Name', 'Fathername', 'Email', 'Phone', 'State', 'Address', 'Major', 'DOB'])

        for s in students:
            writer.writerow([
                s.nrc, s.name, s.fathername, s.email,
                f"'{s.phone}", s.state, s.address, s.major,
                s.dob.strftime('%m-%d-%Y') if s.dob else ''
            ])

        return response

    @action(detail=False, methods=['get'], url_path='export/json')
    def export_students_json(self, request):
        students = Student.objects.all()
        serializer = StudentSerializer(students, many=True)
        return JsonResponse(serializer.data, safe=False)

    @action(detail=False, methods=['post'], url_path='export/selected')
    def export_selected_students(self, request):
        selected_ids = request.data.get('selected_students', [])
        file_format = request.data.get('file_format', 'json')
        students = Student.objects.filter(studentid__in=selected_ids)

        if not students.exists():
            return Response({"error": "⚠️ No students selected for export."}, status=status.HTTP_400_BAD_REQUEST)

        if file_format == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="selected_students.csv"'
            writer = csv.writer(response)
            writer.writerow(['NRC', 'Name', 'Fathername', 'Email', 'Phone', 'State', 'Address', 'Major', 'DOB'])

            for s in students:
                writer.writerow([
                    s.nrc, s.name, s.fathername, s.email,
                    f"'{s.phone}", s.state, s.address, s.major,
                    s.dob.strftime('%m-%d-%Y') if s.dob else ''
                ])
            return response

        elif file_format == 'json':
            serializer = StudentSerializer(students, many=True)
            return JsonResponse(serializer.data, safe=False)

        else:
            return Response({"error": "⚠️ Invalid file format."}, status=status.HTTP_400_BAD_REQUEST)

    @staticmethod
    def parse_date(date_str):
        formats = ['%d-%m-%Y', '%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%b.%d,%Y', '%B %d,%Y']
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date()
            except (ValueError, AttributeError):
                continue
        return None

    @staticmethod
    def clean_phone_number(raw_phone):
        if not raw_phone:
            return ''

        raw_phone = str(raw_phone).strip().replace(' ', '').replace('-', '')

        try:
            if 'e' in raw_phone.lower():
                raw_phone = str(Decimal(raw_phone).to_integral_value())
        except (InvalidOperation, ValueError):
            return ''

        if raw_phone.startswith('+959'):
            return raw_phone
        elif raw_phone.startswith('09'):
            return '+959' + raw_phone[2:]
        elif raw_phone.startswith('959'):
            return '+959' + raw_phone[3:]
        elif raw_phone.startswith('9'):
            return '+959' + raw_phone[1:]
        else:
            return '+959' + raw_phone.lstrip('0')
    """
    @staticmethod
    def clean_phone_number(phone):
        if not phone:
            return None
        phone = re.sub(r'[^\d+]', '', phone)

        if phone.startswith('+959'):
           return phone
        elif phone.startswith('959'):
           return '+959' + phone[3:]
        elif phone.startswith('09'):
           return '+959' + phone[2:]
        elif phone.startswith('9'):
          return '+959' + phone[1:]
        else:
           return phone  # fallback
    """


    @action(detail=False, methods=['post'], url_path='import')
    def import_students(self, request):
        file = request.FILES.get('importFile')
        file_format = request.data.get('file_format', 'csv')
        messages = []

        if not file:
            return Response({'error': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            if file_format == 'csv':
                decoded = file.read().decode('utf-8').splitlines()
                reader = csv.DictReader(decoded)

                for row in reader:
                    try:
                        row = {k.lower(): v.strip() for k, v in row.items()}
                        studentid = row.get('studentid')
                        email = row.get('email')
                        nrc = row.get('nrc')
                        dob_str = row.get('dob')
                        dob = self.parse_date(dob_str) if dob_str else None
                        phone = self.clean_phone_number(row.get('phone', ''))

                        if Student.objects.filter(studentid=studentid).exists():
                            messages.append(f"⚠️ Duplicate student ID: {studentid}")
                            continue
                        if Student.objects.filter(nrc=nrc).exists():
                            messages.append(f"⚠️ Duplicate NRC: {nrc}")
                            continue
                        if Student.objects.filter(email=email).exists():
                            messages.append(f"⚠️ Duplicate Email: {email}")
                            continue
                        #if Student.objects.filter(phone=phone).exists():
                            #messages.append(f"⚠️ Duplicate Phone: {phone}")
                            #continue
                        if dob_str and not dob:
                            messages.append(f"⚠️ Invalid DOB format: {dob_str}")
                            continue

                        Student.objects.create(
                            studentid=studentid,
                            nrc=nrc,
                            name=row.get('name'),
                            fathername=row.get('fathername'),
                            email=email,
                            phone=phone,
                            state=row.get('state'),
                            address=row.get('address'),
                            major=row.get('major'),
                            dob=dob
                        )
                        messages.append(f"✅ Student {studentid} imported successfully.")
                    except Exception as e:
                        messages.append(f"❌ Error importing row: {e}")

            elif file_format == 'json':
                data = json.load(file)
                for item in data:
                    try:
                        studentid = item.get('studentid')
                        email = item.get('email')
                        nrc = item.get('nrc')
                        item['phone'] = self.clean_phone_number(item.get('phone', ''))
                        phone = item['phone']

                        if Student.objects.filter(studentid=studentid).exists():
                            messages.append(f"⚠️ Duplicate student ID: {studentid}")
                            continue
                        if Student.objects.filter(nrc=nrc).exists():
                            messages.append(f"⚠️ Duplicate NRC: {nrc}")
                            continue
                        if Student.objects.filter(email=email).exists():
                            messages.append(f"⚠️ Duplicate Email: {email}")
                            continue
                        if Student.objects.filter(phone=phone).exists():
                            messages.append(f"⚠️ Duplicate Phone: {phone}")
                            continue

                        dob = item.get('dob')
                        if dob:
                            parsed_dob = self.parse_date(dob)
                            if not parsed_dob:
                                messages.append(f"⚠️ Invalid DOB format: {dob}")
                                continue
                            item['dob'] = parsed_dob
                        else:
                            item['dob'] = None

                        Student.objects.create(**item)
                        messages.append(f"✅ Student {studentid} imported successfully.")
                    except Exception as e:
                        messages.append(f"❌ Error importing record: {e}")

            else:
                return Response({'error': 'Invalid file format.'}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({'error': f'Import failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({'messages': messages})

    @action(detail=False, methods=['post'], url_path='export/filtered')
    def export_filtered_students(self, request):
        students_data = request.data.get('students', [])
        file_format = request.data.get('file_format', 'json')

        if not students_data:
            return Response({'error': "⚠️ No student data provided."}, status=status.HTTP_400_BAD_REQUEST)

        if file_format == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment;filename="filtered_student.csv"'
            writer = csv.DictWriter(response, fieldnames=['NRC', 'Name', 'Fathername', 'Email', 'Phone', 'State', 'Address', 'Major', 'DOB'])
            writer.writeheader()
            for student in students_data:
                writer.writerow({
                    'NRC': student.get('nrc', ''),
                    'Name': student.get('name', ''),
                    'Fathername': student.get('fathername', ''),
                    'Email': student.get('email', ''),
                    'Phone': f"'{student.get('phone', '')}",
                    'State': student.get('state', ''),
                    'Address': student.get('address', ''),
                    'Major': student.get('major', ''),
                    'DOB': student.get('dob', ''),
                })
            return response

        elif file_format == 'json':
            return JsonResponse(students_data, safe=False)

        return Response({"error": "⚠️ Invalid file format."}, status=status.HTTP_400_BAD_REQUEST)
