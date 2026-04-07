import 'package:get/get.dart';
import 'realtime_camera_controller.dart';

class RealtimeCameraBinding extends Bindings {
  @override
  void dependencies() {
    Get.lazyPut<RealtimeCameraController>(() => RealtimeCameraController());
  }
}
