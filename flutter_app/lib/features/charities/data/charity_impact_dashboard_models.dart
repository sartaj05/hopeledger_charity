class CharityImpactDashboardData {
  const CharityImpactDashboardData({
    required this.successfulDonations,
    required this.uniqueDonors,
    required this.totalReceivedAmount,
    required this.reportedSpend,
    required this.publishedUpdates,
    required this.milestonesCompleted,
    required this.publicPhotos,
    required this.expenseProofs,
    required this.campaigns,
  });

  factory CharityImpactDashboardData.fromJson(Map<String, dynamic> json) {
    final campaigns = json['campaigns'];
    return CharityImpactDashboardData(
      successfulDonations: _int(json['successful_donations']),
      uniqueDonors: _int(json['unique_donors']),
      totalReceivedAmount: _number(json['total_received_amount']),
      reportedSpend: _number(json['reported_spend']),
      publishedUpdates: _int(json['published_updates']),
      milestonesCompleted: _int(json['milestones_completed']),
      publicPhotos: _int(json['public_photos']),
      expenseProofs: _int(json['expense_proofs']),
      campaigns: campaigns is List
          ? campaigns
                .map((item) => CharityImpactCampaign.fromJson(_map(item)))
                .toList()
          : const [],
    );
  }

  final int successfulDonations;
  final int uniqueDonors;
  final double totalReceivedAmount;
  final double reportedSpend;
  final int publishedUpdates;
  final int milestonesCompleted;
  final int publicPhotos;
  final int expenseProofs;
  final List<CharityImpactCampaign> campaigns;
}

class CharityImpactCampaign {
  const CharityImpactCampaign({
    required this.id,
    required this.title,
    required this.status,
    required this.goalAmount,
    required this.collectedAmount,
    required this.progressPercentage,
    required this.successfulDonations,
    required this.uniqueDonors,
    required this.publishedUpdates,
    required this.milestonesCompleted,
    required this.reportedSpend,
  });

  factory CharityImpactCampaign.fromJson(Map<String, dynamic> json) {
    return CharityImpactCampaign(
      id: _int(json['id']),
      title: _text(json['title'], fallback: 'Campaign'),
      status: _text(json['status'], fallback: 'DRAFT'),
      goalAmount: _number(json['goal_amount']),
      collectedAmount: _number(json['collected_amount']),
      progressPercentage: _number(json['progress_percentage']),
      successfulDonations: _int(json['successful_donations']),
      uniqueDonors: _int(json['unique_donors']),
      publishedUpdates: _int(json['published_updates']),
      milestonesCompleted: _int(json['milestones_completed']),
      reportedSpend: _number(json['reported_spend']),
    );
  }

  final int id;
  final String title;
  final String status;
  final double goalAmount;
  final double collectedAmount;
  final double progressPercentage;
  final int successfulDonations;
  final int uniqueDonors;
  final int publishedUpdates;
  final int milestonesCompleted;
  final double reportedSpend;
}

int _int(Object? value) => int.tryParse('$value') ?? 0;

double _number(Object? value) => double.tryParse('$value') ?? 0;

String _text(Object? value, {String fallback = ''}) {
  final text = '$value';
  return value == null || text == 'null' || text.isEmpty ? fallback : text;
}

Map<String, dynamic> _map(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) {
    return value.map((key, item) => MapEntry('$key', item));
  }
  return <String, dynamic>{};
}
