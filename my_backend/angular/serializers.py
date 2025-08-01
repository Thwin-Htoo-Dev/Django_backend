# serializers.py
from rest_framework import serializers
from .models import Student
import re
from datetime import date

class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'

    def validate_nrc(self, value):
        pattern = r'^(1[0-4]|[1-9])/[A-Za-z]{3,10}\((N|NA)\)\d{6}$'
        if not re.match(pattern, value):
            raise serializers.ValidationError("Invalid NRC format. Example: 1/ABC(N)123456")

        if Student.objects.filter(nrc=value).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError("This NRC already exists.")
        return value

    def validate_phone(self, value):
        if not re.match(r'^\+959\d{7,9}$', value):
            raise serializers.ValidationError("Phone number must start with +959 and have 7 to 9 digits.")
        return value

    def validate_dob(self, value):
        today = date.today()
        age = (today - value).days // 365
        if age < 18:
            raise serializers.ValidationError("Student must be at least 18 years old.")
        return value

    def validate_email(self, value):
        if Student.objects.filter(email=value).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError("This email already exists.")
        return value
