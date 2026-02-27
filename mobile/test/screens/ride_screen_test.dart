import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:saferide/data/models/ride_model.dart';
import 'package:saferide/providers/ride_provider.dart';
import 'package:saferide/presentation/screens/ride/ride_screen.dart';

/// A fake RideNotifier for RideScreen tests.
class FakeRideNotifier extends StateNotifier<RideState>
    implements RideNotifier {
  FakeRideNotifier([RideState? initial]) : super(initial ?? const RideState());

  bool endRideCalled = false;
  bool pauseCalled = false;
  bool resumeCalled = false;
  bool sosCalled = false;
  bool dismissCalled = false;

  void updateState(RideState newState) => state = newState;

  @override
  Future<bool> endRide() async {
    endRideCalled = true;
    state = state.copyWith(phase: RidePhase.completed);
    return true;
  }

  @override
  Future<void> pauseMonitoring() async {
    pauseCalled = true;
    state = state.copyWith(isMonitoring: false);
  }

  @override
  Future<void> resumeMonitoring() async {
    resumeCalled = true;
    state = state.copyWith(isMonitoring: true);
  }

  @override
  Future<void> triggerSOS() async {
    sosCalled = true;
  }

  @override
  Future<void> dismissThreat() async {
    dismissCalled = true;
    state = state.copyWith(clearThreat: true, phase: RidePhase.active);
  }

  @override
  Future<bool> startRide(dynamic vehicleInfo) async => true;
  @override
  Future<void> resumeRide(dynamic ride) async {}
  @override
  void reset() {}
}

RideModel _testRide() => RideModel(
      id: 'test-ride-123',
      userId: 'test-user',
      status: RideStatus.active,
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
      durationSeconds: 125,
    );

Widget _buildTestApp(FakeRideNotifier notifier) {
  return ProviderScope(
    overrides: [
      rideProvider.overrideWith((_) => notifier),
    ],
    child: const MaterialApp(home: RideScreen()),
  );
}

void main() {
  group('RideScreen', () {
    testWidgets('renders app bar and status chips for active ride',
        (tester) async {
      final notifier = FakeRideNotifier(RideState(
        phase: RidePhase.active,
        ride: _testRide(),
        isMonitoring: true,
        isConnected: true,
      ));

      await tester.pumpWidget(_buildTestApp(notifier));

      // App bar title
      expect(find.text('Ride Monitoring'), findsOneWidget);

      // Status chips
      expect(find.text('Recording'), findsOneWidget);
      expect(find.text('0 segments'), findsOneWidget);
      expect(find.text('2:05'), findsOneWidget);

      // Monitoring indicator
      expect(find.text('Monitoring...'), findsOneWidget);

      // Threat level (default safe)
      expect(find.text('SAFE'), findsOneWidget);

      // Control buttons
      expect(find.text('End Ride'), findsOneWidget);
      expect(find.text('SOS'), findsOneWidget);
      expect(find.text('Pause'), findsOneWidget);
    });

    testWidgets('shows transcript entries when present', (tester) async {
      final notifier = FakeRideNotifier(RideState(
        phase: RidePhase.active,
        ride: _testRide(),
        isMonitoring: true,
        isConnected: true,
        transcripts: [
          TranscriptEntry(
            text: 'Hello world',
            speaker: 'passenger',
            timestamp: DateTime.now(),
            threatLevel: 'safe',
          ),
          TranscriptEntry(
            text: 'Second message',
            speaker: 'driver',
            timestamp: DateTime.now(),
            threatLevel: 'safe',
          ),
        ],
      ));

      await tester.pumpWidget(_buildTestApp(notifier));

      expect(find.text('2 segments'), findsOneWidget);
      expect(find.text('Hello world'), findsOneWidget);
      expect(find.text('Second message'), findsOneWidget);
    });

    testWidgets('shows empty state when no transcripts', (tester) async {
      final notifier = FakeRideNotifier(RideState(
        phase: RidePhase.active,
        ride: _testRide(),
        isMonitoring: true,
        isConnected: true,
      ));

      await tester.pumpWidget(_buildTestApp(notifier));

      expect(find.text('Listening for speech...'), findsOneWidget);
    });

    testWidgets('shows connection lost banner when disconnected',
        (tester) async {
      final notifier = FakeRideNotifier(RideState(
        phase: RidePhase.active,
        ride: _testRide(),
        isMonitoring: true,
        isConnected: false,
      ));

      await tester.pumpWidget(_buildTestApp(notifier));

      expect(
          find.text('Offline mode — local Hindi speech detection active'),
          findsOneWidget);
    });

    testWidgets('end ride shows confirmation dialog', (tester) async {
      final notifier = FakeRideNotifier(RideState(
        phase: RidePhase.active,
        ride: _testRide(),
        isMonitoring: true,
        isConnected: true,
      ));

      await tester.pumpWidget(_buildTestApp(notifier));

      await tester.tap(find.text('End Ride'));
      // Use pump() — pumpAndSettle never finishes due to indeterminate
      // CircularProgressIndicator in the monitoring indicator.
      await tester.pump();

      // Confirmation dialog
      expect(find.text('End Ride?'), findsOneWidget);
      expect(find.text('Are you sure you want to end this ride?'),
          findsOneWidget);
      expect(find.text('Cancel'), findsOneWidget);
    });

    testWidgets('SOS button shows confirmation dialog', (tester) async {
      final notifier = FakeRideNotifier(RideState(
        phase: RidePhase.active,
        ride: _testRide(),
        isMonitoring: true,
        isConnected: true,
      ));

      await tester.pumpWidget(_buildTestApp(notifier));

      await tester.tap(find.text('SOS'));
      await tester.pump();

      expect(find.text('Trigger SOS?'), findsOneWidget);
      expect(find.textContaining('emergency alert'), findsOneWidget);
      expect(find.text('TRIGGER SOS'), findsOneWidget);
    });
  });
}
