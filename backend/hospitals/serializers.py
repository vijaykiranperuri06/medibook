from rest_framework import serializers

from .models import Doctor, Hospital, Specialty


class FollowInfoMixin(serializers.Serializer):
    """Adds follower_count and is_following to doctors and hospitals."""

    follower_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()

    def get_follower_count(self, obj):
        return obj.followers.count()

    def get_is_following(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.followers.filter(user=request.user).exists()


class SpecialtySerializer(serializers.ModelSerializer):
    doctor_count = serializers.IntegerField(source="doctors.count", read_only=True)

    class Meta:
        model = Specialty
        fields = ["id", "name", "icon", "description", "doctor_count"]


class DoctorSerializer(FollowInfoMixin, serializers.ModelSerializer):
    specialty_name = serializers.CharField(source="specialty.name", read_only=True)
    specialty_icon = serializers.CharField(source="specialty.icon", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    hospital_city = serializers.CharField(source="hospital.city", read_only=True)
    start_time = serializers.TimeField(format="%H:%M")
    end_time = serializers.TimeField(format="%H:%M")
    recommend_percent = serializers.SerializerMethodField()
    next_available = serializers.SerializerMethodField()

    def get_recommend_percent(self, obj):
        total = getattr(obj, "n_reviews", None)
        if total is None:
            total = obj.reviews.count()
            yes = obj.reviews.filter(would_recommend=True).count()
        else:
            yes = obj.n_recommend
        return round(yes * 100 / total) if total else None

    def get_next_available(self, obj):
        day = obj.next_available_date()
        return day.isoformat() if day else None

    class Meta:
        model = Doctor
        fields = [
            "id",
            "name",
            "specialty",
            "specialty_name",
            "specialty_icon",
            "hospital",
            "hospital_name",
            "hospital_city",
            "qualification",
            "experience_years",
            "consultation_fee",
            "rating",
            "review_count",
            "about",
            "available_days",
            "start_time",
            "end_time",
            "slot_minutes",
            "follower_count",
            "is_following",
            "recommend_percent",
            "next_available",
        ]


class HospitalSerializer(FollowInfoMixin, serializers.ModelSerializer):
    specialties = SpecialtySerializer(many=True, read_only=True)
    doctor_count = serializers.IntegerField(source="doctors.count", read_only=True)

    class Meta:
        model = Hospital
        fields = [
            "id",
            "name",
            "city",
            "address",
            "phone",
            "email",
            "description",
            "rating",
            "beds",
            "emergency_available",
            "established_year",
            "specialties",
            "doctor_count",
            "follower_count",
            "is_following",
        ]


class HospitalDetailSerializer(HospitalSerializer):
    doctors = serializers.SerializerMethodField()

    class Meta(HospitalSerializer.Meta):
        fields = HospitalSerializer.Meta.fields + ["doctors"]

    def get_doctors(self, obj):
        doctors = obj.doctors.select_related("specialty", "hospital")
        return DoctorSerializer(doctors, many=True, context=self.context).data
