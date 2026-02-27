import 'package:flutter_test/flutter_test.dart';
import 'package:saferide/core/config/app_config.dart';
import 'package:saferide/services/model_download_service.dart';

void main() {
  group('ModelFileInfo', () {
    test('default values', () {
      const info = ModelFileInfo(
        name: 'test.onnx',
        url: 'https://example.com/test.onnx',
        minSize: 1000,
      );
      expect(info.name, 'test.onnx');
      expect(info.url, 'https://example.com/test.onnx');
      expect(info.minSize, 1000);
      expect(info.exists, isFalse);
      expect(info.actualSize, 0);
    });

    test('isValid requires exists and sufficient size', () {
      const notExist = ModelFileInfo(
        name: 'a.onnx',
        url: 'https://example.com/a',
        minSize: 100,
        exists: false,
        actualSize: 200,
      );
      expect(notExist.isValid, isFalse);

      const tooSmall = ModelFileInfo(
        name: 'b.onnx',
        url: 'https://example.com/b',
        minSize: 100,
        exists: true,
        actualSize: 50,
      );
      expect(tooSmall.isValid, isFalse);

      const valid = ModelFileInfo(
        name: 'c.onnx',
        url: 'https://example.com/c',
        minSize: 100,
        exists: true,
        actualSize: 200,
      );
      expect(valid.isValid, isTrue);
    });

    test('isValid with exact minimum size', () {
      const exact = ModelFileInfo(
        name: 'd.onnx',
        url: 'https://example.com/d',
        minSize: 100,
        exists: true,
        actualSize: 100,
      );
      expect(exact.isValid, isTrue);
    });

    test('isValid with zero minSize', () {
      const zeroMin = ModelFileInfo(
        name: 'e.onnx',
        url: 'https://example.com/e',
        minSize: 0,
        exists: true,
        actualSize: 0,
      );
      expect(zeroMin.isValid, isTrue);
    });
  });

  group('ModelDownloadService singleton', () {
    test('factory returns same instance', () {
      final a = ModelDownloadService();
      final b = ModelDownloadService();
      expect(identical(a, b), isTrue);
    });

    test('totalModelSizeBytes matches config', () {
      final expected =
          AppConfig.sherpaModelMinSizes.values.fold<int>(0, (a, b) => a + b);
      expect(ModelDownloadService.totalModelSizeBytes, expected);
      // Sanity check: total should be > 90MB (encoder ~12 + decoder ~86 + tokens + vad)
      expect(ModelDownloadService.totalModelSizeBytes, greaterThan(90000000));
    });

    test('cancelDownload does not throw when no active download', () {
      final service = ModelDownloadService();
      // Should not throw when called without an active download
      expect(() => service.cancelDownload(), returnsNormally);
    });
  });

  group('AppConfig sherpa model configuration', () {
    test('all model files have URLs', () {
      expect(AppConfig.sherpaModelFiles.length, 4);
      for (final url in AppConfig.sherpaModelFiles.values) {
        expect(url, startsWith('http'));
      }
    });

    test('all model files have minimum sizes', () {
      for (final name in AppConfig.sherpaModelFiles.keys) {
        expect(AppConfig.sherpaModelMinSizes.containsKey(name), isTrue,
            reason: '$name missing minimum size');
        expect(AppConfig.sherpaModelMinSizes[name], greaterThan(0),
            reason: '$name minSize should be > 0');
      }
    });

    test('model subdirectory is set', () {
      expect(AppConfig.sherpaModelSubdir, isNotEmpty);
    });

    test('whisper language is Hindi', () {
      expect(AppConfig.sherpaWhisperLanguage, 'hi');
    });

    test('whisper task is transcribe', () {
      expect(AppConfig.sherpaWhisperTask, 'transcribe');
    });

    test('numThreads is positive', () {
      expect(AppConfig.sherpaNumThreads, greaterThan(0));
    });
  });
}
