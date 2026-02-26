import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:saferide/providers/ride_provider.dart';
import 'package:saferide/presentation/screens/alert/alert_screen.dart';

/// A fake RideNotifier that records method calls without touching real services.
class FakeRideNotifier extends StateNotifier<RideState>
    implements RideNotifier {
  FakeRideNotifier([RideState? initial]) : super(initial ?? const RideState());

  bool dismissCalled = false;
  bool sosCalled = false;

  @override
  Future<void> dismissThreat() async {
    dismissCalled = true;
    state = state.copyWith(clearThreat: true, phase: RidePhase.active);
  }

  @override
  Future<void> triggerSOS() async {
    sosCalled = true;
  }

  // Stubs for interface completeness — not called in AlertScreen tests.
  @override
  Future<bool> startRide(dynamic vehicleInfo) async => true;
  @override
  Future<void> resumeRide(dynamic ride) async {}
  @override
  Future<void> pauseMonitoring() async {}
  @override
  Future<void> resumeMonitoring() async {}
  @override
  Future<bool> endRide() async => true;
  @override
  void reset() {}
}

Widget _buildTestApp({
  required ThreatData threat,
  required FakeRideNotifier notifier,
}) {
  return ProviderScope(
    overrides: [
      rideProvider.overrideWith((_) => notifier),
    ],
    child: MaterialApp(
      home: AlertScreen(threat: threat),
    ),
  );
}

void main() {
  final testThreat = ThreatData(
    level: 'HIGH',
    categories: ['verbal_abuse', 'threat'],
    transcript: 'test threatening text',
  );

  group('AlertScreen', () {
    // Use a phone-sized surface so the layout doesn't overflow.
    setUp(() {
      final binding = TestWidgetsFlutterBinding.ensureInitialized();
      binding.platformDispatcher.views.first.physicalSize = const Size(1080, 1920);
      binding.platformDispatcher.views.first.devicePixelRatio = 1.0;
    });

    tearDown(() {
      final binding = TestWidgetsFlutterBinding.ensureInitialized();
      binding.platformDispatcher.views.first.resetPhysicalSize();
      binding.platformDispatcher.views.first.resetDevicePixelRatio();
    });

    testWidgets('renders countdown, threat details, and both buttons',
        (tester) async {
      final notifier = FakeRideNotifier();

      await tester.pumpWidget(_buildTestApp(
        threat: testThreat,
        notifier: notifier,
      ));

      // Countdown number (starts at 30)
      expect(find.text('30'), findsOneWidget);

      // Heading
      expect(find.text('THREAT DETECTED'), findsOneWidget);

      // Threat details
      expect(find.textContaining('Level: HIGH'), findsOneWidget);
      expect(find.textContaining('verbal_abuse, threat'), findsOneWidget);
      expect(find.textContaining('test threatening text'), findsOneWidget);

      // Buttons
      expect(find.text("I'M SAFE"), findsOneWidget);
      expect(find.text('SOS NOW'), findsOneWidget);

      // Warning icon
      expect(find.byIcon(Icons.warning_amber_rounded), findsOneWidget);
    });

    testWidgets('countdown decrements each second', (tester) async {
      final notifier = FakeRideNotifier();

      await tester.pumpWidget(_buildTestApp(
        threat: testThreat,
        notifier: notifier,
      ));

      expect(find.text('30'), findsOneWidget);

      // Advance 3 seconds
      await tester.pump(const Duration(seconds: 1));
      expect(find.text('29'), findsOneWidget);

      await tester.pump(const Duration(seconds: 1));
      expect(find.text('28'), findsOneWidget);

      await tester.pump(const Duration(seconds: 1));
      expect(find.text('27'), findsOneWidget);
    });

    testWidgets("I'M SAFE button calls dismissThreat", (tester) async {
      final notifier = FakeRideNotifier();

      await tester.pumpWidget(_buildTestApp(
        threat: testThreat,
        notifier: notifier,
      ));

      await tester.tap(find.text("I'M SAFE"));
      await tester.pumpAndSettle();

      expect(notifier.dismissCalled, isTrue);
      expect(notifier.sosCalled, isFalse);
    });

    testWidgets('SOS NOW button calls triggerSOS', (tester) async {
      final notifier = FakeRideNotifier();

      await tester.pumpWidget(_buildTestApp(
        threat: testThreat,
        notifier: notifier,
      ));

      await tester.tap(find.text('SOS NOW'));
      await tester.pumpAndSettle();

      expect(notifier.sosCalled, isTrue);
      expect(notifier.dismissCalled, isFalse);
    });
  });
}
