import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:saferide/services/sherpa_service.dart';

void main() {
  group('SherpaInitState', () {
    test('enum values exist', () {
      expect(SherpaInitState.values.length, 4);
      expect(SherpaInitState.uninitialized, isNotNull);
      expect(SherpaInitState.loading, isNotNull);
      expect(SherpaInitState.ready, isNotNull);
      expect(SherpaInitState.failed, isNotNull);
    });
  });

  group('SherpaChunkResult', () {
    test('empty result has null fields', () {
      const result = SherpaChunkResult();
      expect(result.partial, isNull);
      expect(result.finalText, isNull);
    });

    test('partial-only result', () {
      const result = SherpaChunkResult(partial: '[Listening...]');
      expect(result.partial, '[Listening...]');
      expect(result.finalText, isNull);
    });

    test('final-only result', () {
      const result = SherpaChunkResult(finalText: 'कहाँ जा रहे हो');
      expect(result.partial, isNull);
      expect(result.finalText, 'कहाँ जा रहे हो');
    });

    test('both partial and final result', () {
      const result = SherpaChunkResult(
        partial: '[Listening...]',
        finalText: 'final text',
      );
      expect(result.partial, '[Listening...]');
      expect(result.finalText, 'final text');
    });
  });

  group('SherpaService singleton', () {
    test('factory returns same instance', () {
      final a = SherpaService();
      final b = SherpaService();
      expect(identical(a, b), isTrue);
    });

    test('initial state is valid enum value', () {
      final service = SherpaService();
      expect(SherpaInitState.values.contains(service.state), isTrue);
    });

    test('isReady requires ready state', () {
      final service = SherpaService();
      // In test environment without native sherpa-onnx, isReady should be false
      expect(service.isReady, isFalse);
    });

    test('stateStream is broadcast', () {
      final service = SherpaService();
      final sub1 = service.stateStream.listen((_) {});
      final sub2 = service.stateStream.listen((_) {});
      sub1.cancel();
      sub2.cancel();
    });

    test('feedChunk returns empty when no session', () async {
      final service = SherpaService();
      final chunk = Uint8List.fromList(List.filled(1600, 0));
      final result = await service.feedChunk(chunk);
      expect(result.partial, isNull);
      expect(result.finalText, isNull);
    });

    test('feedChunk handles empty chunk', () async {
      final service = SherpaService();
      final result = await service.feedChunk(Uint8List(0));
      expect(result.partial, isNull);
      expect(result.finalText, isNull);
    });

    test('feedChunk handles odd-length chunk gracefully', () async {
      final service = SherpaService();
      // Odd number of bytes — PCM16 needs pairs. Should not crash.
      final result = await service.feedChunk(Uint8List.fromList([1, 2, 3]));
      expect(result.partial, isNull);
      expect(result.finalText, isNull);
    });

    test('flushFinalResult returns null when not initialized', () async {
      final service = SherpaService();
      final result = await service.flushFinalResult();
      expect(result, isNull);
    });

    test('closeSession succeeds when no session', () async {
      final service = SherpaService();
      // Should not throw
      await service.closeSession();
    });

    test('createSession fails when not initialized', () async {
      final service = SherpaService();
      final created = await service.createSession();
      expect(created, isFalse);
    });
  });
}
