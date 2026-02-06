import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:saferide/main.dart';

void main() {
  testWidgets('App renders home screen with start ride button',
      (WidgetTester tester) async {
    await tester.pumpWidget(const SafeRideApp());

    // App bar title
    expect(find.text('SafeRide'), findsOneWidget);

    // Start ride card text
    expect(find.text('Start Safe Ride'), findsOneWidget);
    expect(find.text('Begin real-time safety monitoring'), findsOneWidget);

    // Start button
    expect(find.text('START RIDE'), findsOneWidget);

    // Safety status card
    expect(find.text('System Ready'), findsOneWidget);

    // Shield icon in the start ride card
    expect(find.byIcon(Icons.shield), findsOneWidget);
  });
}
