async def fetch_strain_data(strain_name: str) -> dict:
    """Harici kaynaklardan strain verilerini çeker"""
    try:
        # Leafly'den veri çek
        leafly_data = await fetch_from_leafly(strain_name)
        if leafly_data:
            return {
                "name": strain_name,
                "thc_range": leafly_data.get("thc_range", ""),
                "cbd_range": leafly_data.get("cbd_range", ""),
                "parents": leafly_data.get("parents", []),
                "effects": leafly_data.get("effects", []),
                "flavors": leafly_data.get("flavors", []),
                "description": leafly_data.get("description", ""),
                "source": "leafly"
            }
        
        # Cannaconnection'dan veri çek
        canna_data = await fetch_from_cannaconnection(strain_name)
        if canna_data:
            return {
                "name": strain_name,
                "thc_range": canna_data.get("thc_range", ""),
                "cbd_range": canna_data.get("cbd_range", ""),
                "parents": canna_data.get("parents", []),
                "effects": canna_data.get("effects", []),
                "flavors": canna_data.get("flavors", []),
                "description": canna_data.get("description", ""),
                "source": "cannaconnection"
            }
        
        logger.warning(f"Strain verisi bulunamadı: {strain_name}")
        return None
        
    except Exception as e:
        logger.error(f"Veri çekme hatası: {e}")
        raise