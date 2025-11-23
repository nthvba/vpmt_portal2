"""
Serializers for REST API
"""
from rest_framework import serializers
from django.contrib.auth.models import User, Group, Permission
from .models import UserProfile, AuditLog


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for UserProfile model"""
    
    class Meta:
        model = UserProfile
        fields = ['phone', 'department', 'position', 'avatar', 'is_ad_user', 'ad_username', 'last_ad_sync']
        read_only_fields = ['is_ad_user', 'ad_username', 'last_ad_sync']


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    profile = UserProfileSerializer(read_only=True)
    groups_detail = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 
                 'is_staff', 'is_active', 'date_joined', 'last_login', 
                 'groups', 'groups_detail', 'profile']
        read_only_fields = ['date_joined', 'last_login']
    
    def get_groups_detail(self, obj):
        return [{'id': g.id, 'name': g.name} for g in obj.groups.all()]


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating users"""
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'}, label='Confirm Password')
    
    # Profile fields
    phone = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(required=False, allow_blank=True)
    position = serializers.CharField(required=False, allow_blank=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'password2',
                 'is_staff', 'is_active', 'groups', 'phone', 'department', 'position']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs
    
    def create(self, validated_data):
        # Remove password2 and profile fields
        validated_data.pop('password2')
        phone = validated_data.pop('phone', '')
        department = validated_data.pop('department', '')
        position = validated_data.pop('position', '')
        
        # Create user
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            is_staff=validated_data.get('is_staff', False),
            is_active=validated_data.get('is_active', True),
        )
        
        # Set groups
        if 'groups' in validated_data:
            user.groups.set(validated_data['groups'])
        
        # Update profile
        profile = user.profile
        profile.phone = phone
        profile.department = department
        profile.position = position
        profile.save()
        
        return user


class PermissionSerializer(serializers.ModelSerializer):
    """Serializer for Permission model"""
    content_type_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Permission
        fields = ['id', 'name', 'codename', 'content_type', 'content_type_name']
    
    def get_content_type_name(self, obj):
        return str(obj.content_type)


class GroupSerializer(serializers.ModelSerializer):
    """Serializer for Group model"""
    permissions_detail = PermissionSerializer(source='permissions', many=True, read_only=True)
    user_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Group
        fields = ['id', 'name', 'permissions', 'permissions_detail', 'user_count']
    
    def get_user_count(self, obj):
        return obj.user_set.count()


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for AuditLog model"""
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = ['id', 'user', 'user_username', 'action', 'model_name', 
                 'object_id', 'description', 'ip_address', 'user_agent', 'timestamp']
        read_only_fields = ['timestamp']
