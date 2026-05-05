import 'package:baptism/core/router.dart';
import 'package:baptism/core/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class BaptismApp extends ConsumerWidget {
  const BaptismApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);
    return MaterialApp.router(
      title: 'Baptism',
      theme: BaptismTheme.light(),
      darkTheme: BaptismTheme.dark(),
      routerConfig: router,
      debugShowCheckedModeBanner: false,
    );
  }
}
