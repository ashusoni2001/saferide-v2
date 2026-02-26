import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:saferide/main.dart';

void main() {
  testWidgets('App renders login screen for unauthenticated user',
      (WidgetTester tester) async {
    // Mock empty SharedPreferences (no saved auth)
    SharedPreferences.setMockInitialValues({});

    await tester.pumpWidget(
      const ProviderScope(child: SafeRideApp()),
    );

    // Pump a frame to let the async auth check complete
    await tester.pump(const Duration(milliseconds: 500));

    // Login screen elements
    expect(find.text('SafeRide'), findsOneWidget);
    expect(find.text('Real-time passenger safety'), findsOneWidget);
    expect(find.text('GET STARTED'), findsOneWidget);
    expect(find.text('Your Name'), findsOneWidget);
    expect(find.text('User ID'), findsOneWidget);

    // Shield icon on login screen
    expect(find.byIcon(Icons.shield), findsOneWidget);
  });
}
