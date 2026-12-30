import React, {useEffect, useRef, useState} from "react";
import {
    View,
    Text,
    TouchableOpacity,
    SafeAreaView,
    StatusBar,
    ActivityIndicator,
} from "react-native";
import {ScanStyle} from "./ScanScreen.styles";
import {Ionicons} from "@expo/vector-icons";
import {CameraView, useCameraPermissions} from "expo-camera";
import {useRouter} from "expo-router";
import {analyzeImage, cropImageToScanFrame} from "@/features/scan/services/ScanService";

export default function ScanMainScreen() {
    const router = useRouter();

    const cameraRef = useRef<CameraView>(null);
    const [permission, requestPermission] = useCameraPermissions();

    const [isCameraReady, setIsCameraReady] = useState(false);
    const [isProcessing, setIsProcessing] = useState(false);
    const [errorMessage, setErrorMessage] = useState("");

    const handleCaptureAndRead = async () => {
        // router.push({
        //     pathname: "/reading",
        // });

        if (!cameraRef.current || !isCameraReady || isProcessing) {
            return;
        }

        try {
            setIsProcessing(true);
            setErrorMessage("");

            // 1. Chụp ảnh từ Camera
            const photo = await cameraRef.current.takePictureAsync({
                quality: 0.9,
            });

            if (!photo) {
                throw new Error("Không thể chụp ảnh.");
            }

            // 2. Crop ảnh theo khung scan
            const croppedUri = await cropImageToScanFrame(
                photo.uri,
                photo.width,
                photo.height
            );

            // 3. Gửi ảnh lên FastAPI
            const result = await analyzeImage(croppedUri);

            console.log("Analyze result:", result);

            // 4. Chuyển sang màn hình đọc
            router.push({
                pathname: "/reading",
                params: {
                    result: JSON.stringify(result),
                },
            });

        } catch (error) {
            console.error("Analyze image error:", error);

            setErrorMessage(
                "Không thể xử lý tài liệu. Vui lòng thử lại."
            );

        } finally {
            setIsProcessing(false);
        }
    };

    if (!permission) {
        return (
            <SafeAreaView style={ScanStyle.permissionSafeArea}>
                <ActivityIndicator size="large"/>
                <Text style={ScanStyle.permissionCheckingText}>
                    Đang kiểm tra quyền sử dụng camera...
                </Text>
            </SafeAreaView>
        );
    }

    return (
        <SafeAreaView style={ScanStyle.safeArea}>
            <StatusBar barStyle="dark-content"/>

            {/* Header */}
            <View style={ScanStyle.header}>
                <View style={ScanStyle.headerLeft}>
                    <View style={ScanStyle.logoBadge}>
                        <Ionicons name="eye" size={20} color="#FFFFFF"/>
                    </View>
                    <Text style={ScanStyle.logoText}>OpenSight</Text>
                </View>
            </View>

            {/* Phần nội dung quét */}
            <View style={ScanStyle.content}>
                <Text style={ScanStyle.title}>Quét tài liệu</Text>

                <Text style={ScanStyle.description}>
                    Đặt tài liệu trước camera, giữ điện thoại ổn định rồi nhấn Chụp và
                    đọc.
                </Text>

                <View style={ScanStyle.cameraWrapper}>
                    <CameraView
                        ref={cameraRef}
                        style={ScanStyle.camera}
                        facing="back"
                        onCameraReady={() => setIsCameraReady(true)}
                    />

                    {/* Lớp phủ làm tối bên ngoài khung quét */}
                    <View pointerEvents="none" style={ScanStyle.overlayContainer}>
                        <View style={ScanStyle.overlayTop}/>
                        <View style={ScanStyle.overlayMiddle}>
                            <View style={ScanStyle.overlaySide}/>
                            <View style={ScanStyle.overlayClearCenter}/>
                            <View style={ScanStyle.overlaySide}/>
                        </View>
                        <View style={ScanStyle.overlayBottom}/>
                    </View>

                    {/* Viền khung gợi ý căn chỉnh tài liệu */}
                    <View pointerEvents="none" style={ScanStyle.scanFrame}/>
                </View>

                {errorMessage ? (
                    <Text accessibilityRole="alert" style={ScanStyle.errorText}>
                        {errorMessage}
                    </Text>
                ) : null}

                <TouchableOpacity
                    accessibilityRole="button"
                    accessibilityLabel="Chụp ảnh tài liệu và nhận diện văn bản"
                    disabled={!isCameraReady || isProcessing}
                    onPress={handleCaptureAndRead}
                    activeOpacity={0.8}
                    style={[
                        ScanStyle.captureButton,
                        (!isCameraReady || isProcessing) && ScanStyle.captureButtonDisabled,
                    ]}
                >
                    {isProcessing ? (
                        <ActivityIndicator color="#FFFFFF"/>
                    ) : (
                        <Ionicons name="scan-outline" size={22} color="#FFFFFF"/>
                    )}

                    <Text style={ScanStyle.captureButtonText}>
                        {isProcessing ? "Đang nhận diện văn bản..." : "Chụp và đọc"}
                    </Text>
                </TouchableOpacity>
            </View>
        </SafeAreaView>
    );
}
