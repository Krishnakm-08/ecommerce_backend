from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status
from django.core.mail import send_mail
import random

from .models import CustomUser
from .serializers import (
    RegisterSerializer, LoginSerializer, ForgotPasswordSerializer, VerifyOtpSerializer,
    ResendOtpSerializer, ResetPasswordSerializer, ChangePasswordSerializer, UserSerializer
)


@api_view(['POST'])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        send_mail(
            'Your Ecommerce OTP',
            f'Hello {user.username}, your OTP is {user.otp}',
            from_email=None,
            recipient_list=[user.email],
            fail_silently=False,
        )
        return Response({'message': 'User registered successfully. OTP sent to email.'})
    return Response(serializer.errors, status=400)


@api_view(['POST'])
def verify_otp(request):
    serializer = VerifyOtpSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']
        for_reset = serializer.validated_data.get('for_reset', False)

        try:
            user = CustomUser.objects.get(email=email)
            if user.otp == otp:
                if not for_reset:
                    user.is_verified = True
                    user.otp = None
                    user.save()
                    return Response({'message': 'Account verified successfully'})
                return Response({'message': 'OTP verified for password reset'})
            return Response({'error': 'Invalid OTP'}, status=400)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)
    return Response(serializer.errors, status=400)


@api_view(['POST'])
def resend_otp(request):
    serializer = ResendOtpSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        try:
            user = CustomUser.objects.get(email=email)
            user.otp = str(random.randint(100000, 999999))
            user.save()
            send_mail(
                'Your OTP Has Been Resent',
                f'Your new OTP is: {user.otp}',
                from_email=None,
                recipient_list=[user.email],
                fail_silently=False,
            )
            return Response({'message': 'OTP resent successfully'})
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)
    return Response(serializer.errors, status=400)


@api_view(['POST'])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        if not user.is_verified and not user.is_superuser:
            return Response({'error': 'Account not verified'}, status=401)

        refresh = RefreshToken.for_user(user)
        user_data = UserSerializer(user).data
        return Response({
            'message': 'Login successful',
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': user_data
        })
    return Response(serializer.errors, status=400)


@api_view(['POST'])
def forgot_password(request):
    serializer = ForgotPasswordSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        try:
            user = CustomUser.objects.get(email=email)
            user.otp = str(random.randint(100000, 999999))
            user.save()
            send_mail(
                'Password Reset OTP',
                f'Your OTP for resetting your password is: {user.otp}',
                from_email=None,
                recipient_list=[user.email],
                fail_silently=False,
            )
            return Response({'message': 'OTP sent for password reset'})
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)
    return Response(serializer.errors, status=400)


@api_view(['POST'])
def reset_password(request):
    serializer = ResetPasswordSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']
        new_password = serializer.validated_data['new_password']

        try:
            user = CustomUser.objects.get(email=email)
            if user.otp == otp:
                user.set_password(new_password)
                user.otp = None
                user.save()
                return Response({'message': 'Password reset successful'})
            return Response({'error': 'Invalid OTP'}, status=400)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)
    return Response(serializer.errors, status=400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@authentication_classes([JWTAuthentication])
def change_password(request):
    serializer = ChangePasswordSerializer(data=request.data)
    if serializer.is_valid():
        user = request.user
        current_password = serializer.validated_data['current_password']

        if not user.check_password(current_password):
            return Response({'error': 'Current password incorrect'}, status=400)

        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'message': 'Password changed successfully'})
    return Response(serializer.errors, status=400)
