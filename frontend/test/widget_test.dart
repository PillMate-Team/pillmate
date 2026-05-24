import 'package:flutter_test/flutter_test.dart';
import 'package:pillmate_flutter/main.dart';

void main() {
  testWidgets('PillMate app renders login screen', (tester) async {
    await tester.pumpWidget(const PillMateApp());

    expect(find.text('PillMate'), findsOneWidget);
    expect(find.text('로그인'), findsOneWidget);
  });
}
