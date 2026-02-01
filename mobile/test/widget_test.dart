import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:saferide/main.dart';

void main() {
  testWidgets('App renders placeholder screen', (WidgetTester tester) async {
    await tester.pumpWidget(const SafeRideApp());

    expect(find.text('SafeRide V2'), findsOneWidget);
    expect(find.text('Real-time Safety Monitoring'), findsOneWidget);
    expect(find.byIcon(Icons.shield_outlined), findsOneWidget);
  });
}
