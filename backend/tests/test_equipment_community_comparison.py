from test_online import online, headers


def test_comparison_only_reveals_explicitly_shared_active_equipment(online):
    for id, user in ((1, 'alice'), (2, 'bob')):
        assert online.patch(f'/online/characters/{id}/visibility', headers=headers(user), json={'public': True}).status_code == 200
        assert online.patch(f'/characters/{id}', headers=headers(user), json={'level': 500, 'vocation': 'Elite Knight', 'equipment': {'active_id': 'active', 'sets': [
            {'id': 'active', 'name': 'Private label', 'slots': {'body': {'name': 'Falcon Plate', 'catalog_name': 'Falcon Plate'}}},
            {'id': 'plan', 'name': 'Secret purchase plan', 'slots': {'head': {'name': 'Falcon Coif'}}}
        ]}}).status_code == 200
    def compare():
        response = online.get('/online/profiles/2/compare?mine=1', headers=headers())
        assert response.status_code == 200
        return response.json()
    data = compare()
    assert data['equipment'] == {'status': 'private'}
    assert 'bestiary' in data and 'bosstiary' in data
    online.patch('/online/characters/2/visibility', headers=headers('bob'), json={'equipment_public': True})
    assert compare()['equipment'] == {'status': 'private'}
    online.patch('/online/characters/1/visibility', headers=headers(), json={'equipment_public': True})
    equipment = compare()['equipment']
    assert equipment['status'] == 'shared'
    assert equipment['mine']['set']['name'] == 'Conjunto ativo'
    assert set(equipment['theirs']['set']['slots']) == {'body'}
    assert equipment['theirs']['weapon'] is None
    assert 'Secret purchase plan' not in str(equipment) and 'Private label' not in str(equipment)
    assert 'prices' not in str(equipment)
    online.patch('/online/characters/2/visibility', headers=headers('bob'), json={'equipment_public': False})
    assert compare()['equipment'] == {'status': 'private'}
