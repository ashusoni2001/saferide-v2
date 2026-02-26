import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:saferide/services/offline_queue.dart';

void main() {
  group('OfflineEvent', () {
    test('toJson round-trip', () {
      final event = OfflineEvent(
        type: 'transcript',
        data: {'text': 'hello world', 'speaker': 'offline'},
        rideId: 'ride-123',
        timestamp: DateTime.utc(2026, 2, 25, 12, 0, 0),
      );

      final json = event.toJson();
      expect(json['type'], 'transcript');
      expect(json['data']['text'], 'hello world');
      expect(json['ride_id'], 'ride-123');
      expect(json['timestamp'], '2026-02-25T12:00:00.000Z');

      final restored = OfflineEvent.fromJson(json);
      expect(restored.type, event.type);
      expect(restored.data['text'], event.data['text']);
      expect(restored.rideId, event.rideId);
      expect(restored.timestamp, event.timestamp);
    });

    test('toJson with null rideId', () {
      final event = OfflineEvent(
        type: 'threat',
        data: {'level': 'high', 'categories': ['threat']},
      );

      final json = event.toJson();
      expect(json['ride_id'], isNull);
      expect(json['type'], 'threat');
      expect(json['timestamp'], isNotNull);
    });

    test('fromJson creates valid event', () {
      final json = {
        'type': 'threat',
        'data': {
          'level': 'critical',
          'categories': ['kidnapping'],
          'keywords': ['कहाँ ले जा रहे हो'],
          'transcript': 'test',
        },
        'ride_id': 'ride-456',
        'timestamp': '2026-02-25T15:30:00.000Z',
      };

      final event = OfflineEvent.fromJson(json);
      expect(event.type, 'threat');
      expect(event.data['level'], 'critical');
      expect(event.rideId, 'ride-456');
      expect(event.timestamp.hour, 15);
    });

    test('default timestamp is now', () {
      final before = DateTime.now();
      final event = OfflineEvent(type: 'transcript', data: {'text': 'hi'});
      final after = DateTime.now();

      expect(event.timestamp.isAfter(before.subtract(const Duration(seconds: 1))), isTrue);
      expect(event.timestamp.isBefore(after.add(const Duration(seconds: 1))), isTrue);
    });
  });

  group('OfflineQueue', () {
    late OfflineQueue queue;

    setUp(() {
      // Mock SharedPreferences to avoid platform channel issues
      SharedPreferences.setMockInitialValues({});
      queue = OfflineQueue();
      // Drain any leftover from previous tests (singleton)
      queue.drainAll();
    });

    test('starts empty', () {
      expect(queue.isEmpty, isTrue);
      expect(queue.length, 0);
    });

    test('enqueue increases length', () {
      queue.enqueue(OfflineEvent(
        type: 'transcript',
        data: {'text': 'hello'},
        rideId: 'ride-1',
      ));
      expect(queue.length, 1);
      expect(queue.isEmpty, isFalse);
    });

    test('enqueueTranscript creates correct event', () {
      queue.enqueueTranscript(
        text: 'test transcript',
        rideId: 'ride-1',
        speaker: 'driver',
      );
      expect(queue.length, 1);

      final events = queue.drainAll();
      expect(events.length, 1);
      expect(events.first.type, 'transcript');
      expect(events.first.data['text'], 'test transcript');
      expect(events.first.data['speaker'], 'driver');
      expect(events.first.rideId, 'ride-1');
    });

    test('enqueueTranscript uses offline as default speaker', () {
      queue.enqueueTranscript(text: 'hi', rideId: null);
      final events = queue.drainAll();
      expect(events.first.data['speaker'], 'offline');
    });

    test('enqueueThreat creates correct event', () {
      queue.enqueueThreat(
        level: 'critical',
        categories: ['threat', 'kidnapping'],
        keywords: ['kill', 'wrong route'],
        rideId: 'ride-2',
        transcript: 'I will kill you, wrong route',
      );
      expect(queue.length, 1);

      final events = queue.drainAll();
      expect(events.first.type, 'threat');
      expect(events.first.data['level'], 'critical');
      expect(events.first.data['categories'], ['threat', 'kidnapping']);
      expect(events.first.data['keywords'], ['kill', 'wrong route']);
      expect(events.first.data['transcript'], 'I will kill you, wrong route');
    });

    test('drainAll returns all events and empties queue', () {
      queue.enqueueTranscript(text: 'one', rideId: 'r1');
      queue.enqueueTranscript(text: 'two', rideId: 'r1');
      queue.enqueueTranscript(text: 'three', rideId: 'r1');
      expect(queue.length, 3);

      final events = queue.drainAll();
      expect(events.length, 3);
      expect(queue.isEmpty, isTrue);
      expect(queue.length, 0);
    });

    test('drainAll on empty queue returns empty list', () {
      final events = queue.drainAll();
      expect(events, isEmpty);
    });

    test('loadFromDisk loads persisted events', () async {
      // Pre-populate SharedPreferences with serialized events
      final events = [
        OfflineEvent(
          type: 'transcript',
          data: {'text': 'persisted text', 'speaker': 'offline'},
          rideId: 'ride-old',
          timestamp: DateTime.utc(2026, 2, 24, 10, 0, 0),
        ),
      ];
      final json = jsonEncode(events.map((e) => e.toJson()).toList());
      SharedPreferences.setMockInitialValues({
        'saferide_offline_queue': json,
      });

      // Drain existing (from singleton), then load
      queue.drainAll();
      await queue.loadFromDisk();

      expect(queue.length, 1);
      final loaded = queue.drainAll();
      expect(loaded.first.data['text'], 'persisted text');
      expect(loaded.first.rideId, 'ride-old');
    });

    test('loadFromDisk handles empty storage', () async {
      SharedPreferences.setMockInitialValues({});
      queue.drainAll();
      await queue.loadFromDisk();
      expect(queue.isEmpty, isTrue);
    });
  });
}
