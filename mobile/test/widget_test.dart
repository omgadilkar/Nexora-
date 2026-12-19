import 'package:flutter_test/flutter_test.dart';
import 'package:nexora_mobile/main.dart';

void main() {
  testWidgets('NEXORA mobile app renders login screen', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const NexoraApp());

    expect(find.text('NEXORA ERP'), findsOneWidget);
    expect(find.text('Sign In'), findsOneWidget);
  });
}
