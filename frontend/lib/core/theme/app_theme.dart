import 'package:flutter/material.dart';

class AppTheme {
  static const Color primaryBlue = Color(0xFF0084CE);
  static const Color secondaryBlue = Color(0xFFE6F0FF);
  static const Color backgroundSlate = Color(0xFFF4F7F9);
  static const Color accentRose = Color(0xFFE11D48);
  static const Color accentAmber = Color(0xFFD97706);
  static const Color textDark = Color(0xFF1E293B);

  static ThemeData get lightTheme {
    return ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: primaryBlue,
        primary: primaryBlue,
        secondary: secondaryBlue,
        background: backgroundSlate,
        surface: Colors.white,
      ),
      textTheme: const TextTheme(
        displayLarge: TextStyle(
          color: textDark,
          fontWeight: FontWeight.bold,
          fontSize: 24,
        ),
        bodyLarge: TextStyle(
          color: textDark,
          fontSize: 16,
        ),
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
        ),
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: Colors.white,
        elevation: 0,
        centerTitle: false,
        iconTheme: IconThemeData(color: textDark),
      ),
    );
  }
}
