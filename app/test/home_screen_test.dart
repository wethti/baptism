import 'package:baptism/core/app.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('home screen renders welcome copy', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: BaptismApp()));
    await tester.pumpAndSettle();

    expect(find.text('Baptism'), findsOneWidget);
    expect(find.text('Welcome'), findsOneWidget);
    expect(find.byIcon(Icons.church), findsOneWidget);
  });
}
