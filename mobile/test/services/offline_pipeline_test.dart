import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:saferide/services/keyword_classifier.dart';
import 'package:saferide/services/offline_pipeline.dart';
import 'package:saferide/services/sherpa_service.dart';

void main() {
  group('OfflinePipelineResult', () {
    test('default values', () {
      final result = OfflinePipelineResult();
      expect(result.transcript, isNull);
      expect(result.threat, isNull);
      expect(result.isPartial, isFalse);
      expect(result.hasThreat, isFalse);
      expect(result.timestamp, isNotNull);
    });

    test('partial result', () {
      final result = OfflinePipelineResult(
        transcript: 'partial text',
        isPartial: true,
      );
      expect(result.transcript, 'partial text');
      expect(result.isPartial, isTrue);
      expect(result.hasThreat, isFalse);
    });

    test('final result without threat', () {
      final result = OfflinePipelineResult(
        transcript: 'safe text here',
        isPartial: false,
      );
      expect(result.transcript, 'safe text here');
      expect(result.isPartial, isFalse);
      expect(result.hasThreat, isFalse);
    });

    test('result with threat', () {
      const threat = KeywordClassifierResult(
        level: 'critical',
        score: 0.95,
        categories: ['threat'],
        matchedKeywords: ['kill'],
      );
      final result = OfflinePipelineResult(
        transcript: 'I will kill you',
        threat: threat,
      );
      expect(result.hasThreat, isTrue);
      expect(result.threat!.level, 'critical');
      expect(result.threat!.matchedKeywords, contains('kill'));
    });

    test('hasThreat false when threat is safe', () {
      const safeThreat = KeywordClassifierResult(
        level: 'safe',
        score: 0.0,
        categories: [],
        matchedKeywords: [],
      );
      final result = OfflinePipelineResult(
        transcript: 'hello',
        threat: safeThreat,
      );
      // isThreat is false for safe results, so hasThreat should be false
      expect(result.hasThreat, isFalse);
    });

    test('timestamp defaults to now', () {
      final before = DateTime.now();
      final result = OfflinePipelineResult(transcript: 'test');
      final after = DateTime.now();

      expect(
        result.timestamp
            .isAfter(before.subtract(const Duration(seconds: 1))),
        isTrue,
      );
      expect(
        result.timestamp.isBefore(after.add(const Duration(seconds: 1))),
        isTrue,
      );
    });

    test('custom timestamp preserved', () {
      final ts = DateTime.utc(2026, 2, 26, 10, 30, 0);
      final result = OfflinePipelineResult(
        transcript: 'test',
        timestamp: ts,
      );
      expect(result.timestamp, ts);
    });
  });

  group('OfflinePipeline singleton', () {
    test('factory returns same instance', () {
      final a = OfflinePipeline();
      final b = OfflinePipeline();
      expect(identical(a, b), isTrue);
    });

    test('initial state is not listening', () {
      final pipeline = OfflinePipeline();
      expect(pipeline.isListening, isFalse);
    });

    test('isAvailable reflects Sherpa state', () {
      final pipeline = OfflinePipeline();
      // Without native sherpa-onnx, model is not loaded
      expect(pipeline.isAvailable, isFalse);
    });

    test('sherpaState accessible', () {
      final pipeline = OfflinePipeline();
      expect(SherpaInitState.values.contains(pipeline.sherpaState), isTrue);
    });

    test('results stream is broadcast', () {
      final pipeline = OfflinePipeline();
      // Should be able to listen multiple times (broadcast)
      final sub1 = pipeline.results.listen((_) {});
      final sub2 = pipeline.results.listen((_) {});
      sub1.cancel();
      sub2.cancel();
    });

    test('feedAudioChunk no-ops when not listening', () async {
      final pipeline = OfflinePipeline();
      // Should not throw when not listening
      await pipeline.feedAudioChunk(Uint8List.fromList([0, 0, 0, 0]));
    });

    test('stopListening no-ops when not listening', () async {
      final pipeline = OfflinePipeline();
      // Should not throw
      await pipeline.stopListening();
    });
  });
}
