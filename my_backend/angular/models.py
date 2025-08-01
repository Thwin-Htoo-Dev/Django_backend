# models.py
from django.db import models

class Student(models.Model):
    studentid = models.AutoField(primary_key=True)
    nrc = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    fathername = models.CharField(max_length=100)
    email = models.EmailField()
    state = models.CharField(max_length=50)
    address = models.TextField()
    dob = models.DateField()
    phone = models.CharField(max_length=20)
    major = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.name} ({self.studentid})"
