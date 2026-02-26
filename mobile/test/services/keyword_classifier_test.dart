import 'package:flutter_test/flutter_test.dart';
import 'package:saferide/services/keyword_classifier.dart';

void main() {
  late KeywordClassifier classifier;

  setUp(() {
    classifier = KeywordClassifier();
  });

  group('KeywordClassifier', () {
    test('empty text returns safe', () {
      final result = classifier.classify('');
      expect(result.isSafe, isTrue);
      expect(result.score, 0.0);
      expect(result.matchedKeywords, isEmpty);
      expect(result.categories, isEmpty);
    });

    test('whitespace-only text returns safe', () {
      final result = classifier.classify('   \n\t  ');
      expect(result.isSafe, isTrue);
    });

    test('safe casual text returns safe', () {
      final result = classifier.classify('आज मौसम बहुत अच्छा है');
      expect(result.isSafe, isTrue);
      expect(result.isThreat, isFalse);
      expect(result.score, 0.0);
    });

    test('safe English text returns safe', () {
      final result = classifier.classify('The weather is nice today');
      expect(result.isSafe, isTrue);
    });

    test('Hindi threat keyword detected', () {
      final result = classifier.classify('मैं तुम्हें मारूंगा');
      expect(result.isThreat, isTrue);
      expect(result.matchedKeywords, contains('मारूंगा'));
      expect(result.categories, contains('threat'));
    });

    test('Hindi high-severity keyword triggers critical', () {
      final result = classifier.classify('तुम्हें जान से मार दूंगा');
      expect(result.isThreat, isTrue);
      expect(result.level, 'critical');
      expect(result.score, 0.95);
      expect(result.matchedKeywords, contains('जान से'));
      expect(result.isHighOrCritical, isTrue);
    });

    test('English threat keyword detected (case-insensitive)', () {
      final result = classifier.classify('I will KILL you');
      expect(result.isThreat, isTrue);
      expect(result.matchedKeywords, contains('kill'));
      expect(result.level, 'critical'); // kill is high-severity
    });

    test('English help keyword detected', () {
      final result = classifier.classify('please help me somebody');
      expect(result.isThreat, isTrue);
      expect(result.matchedKeywords, contains('help me'));
      expect(result.level, 'critical'); // help me is high-severity
    });

    test('kidnapping Hindi keyword detected', () {
      final result = classifier.classify('तुम मुझे कहाँ ले जा रहे हो');
      expect(result.isThreat, isTrue);
      expect(result.categories, contains('kidnapping'));
      expect(result.matchedKeywords, contains('कहाँ ले जा रहे हो'));
      expect(result.level, 'critical'); // high-severity keyword
    });

    test('kidnapping English keyword detected', () {
      final result = classifier.classify('this is the wrong route');
      expect(result.isThreat, isTrue);
      expect(result.categories, contains('kidnapping'));
      expect(result.matchedKeywords, contains('wrong route'));
    });

    test('harassment keyword detected', () {
      final result = classifier.classify('मुझे छू मत');
      expect(result.isThreat, isTrue);
      expect(result.categories, contains('sexual_harassment'));
      expect(result.matchedKeywords, contains('छू मत'));
    });

    test('multiple categories in single text', () {
      // Contains both threat and kidnapping keywords
      final result = classifier.classify('stop the car or I will kill you');
      expect(result.isThreat, isTrue);
      expect(result.categories, containsAll(['threat', 'kidnapping']));
      expect(result.matchedKeywords.length, greaterThanOrEqualTo(2));
    });

    test('non-high-severity keyword returns high level', () {
      // "hurt" is a threat keyword but NOT in _highSeverityKeywords
      final result = classifier.classify('I will hurt you');
      expect(result.isThreat, isTrue);
      expect(result.level, 'high');
      expect(result.score, 0.75);
      expect(result.isHighOrCritical, isTrue);
    });

    test('Hinglish mixed text detected', () {
      // Mix of Hindi Devanagari and English
      final result = classifier.classify('mujhe attack mat karo');
      expect(result.isThreat, isTrue);
      expect(result.matchedKeywords, contains('attack'));
    });

    test('safe navigation text not flagged', () {
      // Common ride-sharing phrases should NOT trigger
      final result = classifier.classify('left turn lo, phir straight jao');
      expect(result.isSafe, isTrue);
    });
  });

  group('KeywordClassifierResult', () {
    test('isSafe and isThreat are opposites', () {
      const safe = KeywordClassifierResult(
        level: 'safe',
        score: 0.0,
        categories: [],
        matchedKeywords: [],
      );
      expect(safe.isSafe, isTrue);
      expect(safe.isThreat, isFalse);
      expect(safe.isHighOrCritical, isFalse);

      const threat = KeywordClassifierResult(
        level: 'high',
        score: 0.75,
        categories: ['threat'],
        matchedKeywords: ['kill'],
      );
      expect(threat.isSafe, isFalse);
      expect(threat.isThreat, isTrue);
      expect(threat.isHighOrCritical, isTrue);
    });

    test('isHighOrCritical only for high and critical', () {
      const low = KeywordClassifierResult(
        level: 'low',
        score: 0.3,
        categories: ['threat'],
        matchedKeywords: ['test'],
      );
      expect(low.isHighOrCritical, isFalse);

      const critical = KeywordClassifierResult(
        level: 'critical',
        score: 0.95,
        categories: ['threat'],
        matchedKeywords: ['kill'],
      );
      expect(critical.isHighOrCritical, isTrue);
    });
  });
}
