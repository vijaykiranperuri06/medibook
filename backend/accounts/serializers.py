from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import CONDITION_FIELDS, HealthProfile

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True, default=None)
    doctor_id = serializers.SerializerMethodField()
    age = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone",
            "role",
            "address",
            "date_of_birth",
            "age",
            "hospital",
            "hospital_name",
            "doctor_id",
        ]
        read_only_fields = ["id", "username", "role", "hospital"]

    def get_doctor_id(self, obj):
        profile = getattr(obj, "doctor_profile", None)
        return profile.id if profile else None


class RegisterSerializer(serializers.ModelSerializer):
    """Public sign-up always creates a PATIENT account (staff accounts are created by admins)."""

    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password", "first_name", "last_name", "phone"]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        candidate = User(username=attrs.get("username"), email=attrs.get("email"))
        validate_password(attrs["password"], user=candidate)
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, role="patient", **validated_data)
        HealthProfile.objects.create(user=user)
        return user


class HealthProfileSerializer(serializers.ModelSerializer):
    # These two live on the User model but are edited from the same form
    date_of_birth = serializers.DateField(source="user.date_of_birth", required=False, allow_null=True)
    phone = serializers.CharField(source="user.phone", required=False, allow_blank=True)
    age = serializers.IntegerField(source="user.age", read_only=True)
    bmi = serializers.FloatField(read_only=True)
    conditions = serializers.SerializerMethodField()
    completeness = serializers.SerializerMethodField()
    condition_fields = serializers.SerializerMethodField()

    class Meta:
        model = HealthProfile
        fields = [
            "gender",
            "blood_group",
            "height_cm",
            "weight_kg",
            "date_of_birth",
            "phone",
            "age",
            "bmi",
            *[f for f, _ in CONDITION_FIELDS],
            "other_conditions",
            "allergies",
            "current_medications",
            "past_surgeries",
            "smoking",
            "alcohol",
            "emergency_contact_name",
            "emergency_contact_relation",
            "emergency_contact_phone",
            "conditions",
            "completeness",
            "condition_fields",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def get_conditions(self, obj):
        return obj.condition_labels()

    def get_completeness(self, obj):
        return obj.completeness()

    def get_condition_fields(self, obj):
        return [{"key": k, "label": label} for k, label in CONDITION_FIELDS]

    def validate_height_cm(self, value):
        if value is not None and not 50 <= value <= 250:
            raise serializers.ValidationError("Enter height in centimetres (50–250).")
        return value

    def validate_weight_kg(self, value):
        if value is not None and not 2 <= value <= 400:
            raise serializers.ValidationError("Enter weight in kilograms (2–400).")
        return value

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        for field, value in user_data.items():
            setattr(instance.user, field, value)
        if user_data:
            instance.user.save(update_fields=list(user_data.keys()))
        return super().update(instance, validated_data)
